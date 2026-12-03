"""Write sitemap.xml for a built STEMEd+ site, so search engines find every page, listing pages too.

Run from a site's publish workflow after the build, on the folder that gets published:

    python /path/to/stemedplus-theme/sitemap.py OUTPUT_DIR https://stemedplus.github.io/<site>/

Every .html page with a <title> is listed (index.html as its folder's address), except pages that ask
not to be indexed (<meta name="robots" content="noindex">) and redirect pages. Files without a
<title> are fragments for pasting elsewhere, not pages, and are left out. Run it again on each publish:
the sitemap is rebuilt from what is there.
"""
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

TITLE = re.compile(r"<title[\s>]", re.I)
NOINDEX = re.compile(r'<meta\s+name="robots"\s+content="[^"]*noindex', re.I)
REDIRECT = re.compile(r'<meta\s+http-equiv="refresh"', re.I)


def page_urls(out: Path, base: str) -> list:
    base = base.rstrip("/") + "/"
    urls = []
    for path in sorted(out.rglob("*.html")):
        rel = path.relative_to(out).as_posix()
        if any(part.startswith((".", "_")) for part in rel.split("/")):
            continue
        head = path.read_text(encoding="utf-8", errors="replace")[:20000]
        if not TITLE.search(head) or NOINDEX.search(head) or REDIRECT.search(head):
            continue
        if rel == "index.html":
            rel = ""
        elif rel.endswith("/index.html"):
            rel = rel[: -len("index.html")]
        urls.append(base + rel)
    return urls


def render(urls: list) -> str:
    rows = "".join(f"  <url><loc>{escape(u)}</loc></url>\n" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows + "</urlset>\n")


def main(argv) -> int:
    if len(argv) != 3 or not argv[2].startswith("https://"):
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(argv[1])
    if not out.is_dir():
        print(f"sitemap: {out} is not a folder", file=sys.stderr)
        return 1
    urls = page_urls(out, argv[2])
    (out / "sitemap.xml").write_text(render(urls), encoding="utf-8")
    print(f"sitemap: {len(urls)} page(s) in {out / 'sitemap.xml'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
