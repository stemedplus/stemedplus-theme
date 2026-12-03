"""Search and share tags for STEMEd+ pages.

`tags()` builds the block that apply.py keeps in each page's <head>: Open Graph and Twitter tags,
so a link pasted into an email list, Slack, LinkedIn or Bluesky shows a title, a summary and a
STEMEd+ picture, plus the Search Console verification tag when seo.json has one. The block sits
between `<!-- sp-share -->` and `<!-- /sp-share -->` and is rebuilt on every run.

Title and description come from the page's own <title> and <meta name="description">, so a page
reads the same in a search result and in a share card. The picture is one 1200x630 PNG per site,
hosted with Start Here (`home/share/<site>.png`), named after the site's address.
"""
import html
import json
import re
from pathlib import Path

SEO_FILE = Path(__file__).with_name("seo.json")
BLOCK = re.compile(r"<!-- sp-share -->.*?<!-- /sp-share -->\n?", re.S)
TITLE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
DESCRIPTION = re.compile(r'<meta\s+name="description"\s+content="([^"]*)"', re.I)
GITHUB = re.compile(r"^https://stemedplus\.github\.io/([^/]+)/")


def load_seo(path: Path = SEO_FILE) -> dict:
    seo = json.loads(path.read_text(encoding="utf-8"))
    for key in ("site_name", "image_base", "default_image"):
        if not seo.get(key):
            raise ValueError(f"seo.json: {key} is missing")
    return seo


def page_url(current: str, file: str) -> str:
    """The page's own address: the site address for index.html, the site address plus the file
    name for another page at the site's top level. "" when it can't be told."""
    name = Path(file).name
    if not current or not name.endswith(".html"):
        return ""
    return current if name == "index.html" else current + name


def image_for(url: str, seo: dict) -> str:
    m = GITHUB.match(url or "")
    name = m.group(1).lower() if m else seo["default_image"]
    if name not in seo.get("images", [name]):
        name = seo["default_image"]
    return f"{seo['image_base']}{name}.png"


def attr(value: str) -> str:
    return html.escape(html.unescape(" ".join(value.split())), quote=True)


def tags(text: str, url: str, seo: dict, image: str = "") -> str:
    """The share block for a page whose HTML is `text`. Raises ValueError if it has no <title>."""
    title = TITLE.search(text)
    if not title:
        raise ValueError("no <title> to share")
    desc = DESCRIPTION.search(text)
    image = image or image_for(url, seo)
    lines = [
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{attr(seo["site_name"])}">',
        f'<meta property="og:title" content="{attr(title.group(1))}">',
    ]
    if desc:
        lines.append(f'<meta property="og:description" content="{attr(desc.group(1))}">')
    if url:
        lines.append(f'<meta property="og:url" content="{attr(url)}">')
    lines += [
        f'<meta property="og:image" content="{attr(image)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{attr(seo["site_name"])}">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    if seo.get("google_site_verification"):
        lines.append(f'<meta name="google-site-verification" content="{attr(seo["google_site_verification"])}">')
    return "<!-- sp-share -->\n" + "\n".join(lines) + "\n<!-- /sp-share -->\n"


def with_share(text: str, block: str) -> str:
    """Refresh the share block, or add it before </head>."""
    new, n = BLOCK.subn(lambda m: block, text)
    if n:
        return new
    end = text.find("</head>")
    if end == -1:
        raise ValueError("no </head> to put the share tags before")
    return text[:end] + block + text[end:]
