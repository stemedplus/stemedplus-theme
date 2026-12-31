import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import apply  # noqa: E402
import share  # noqa: E402
import sitemap  # noqa: E402
import sp_bar  # noqa: E402

FUNDING = "https://stemedplus.github.io/stemed-funding/"
OLD_BAND = ('<div class="sp-bar"><div class="sp-in"><a class="sp-logo" href="https://stemedplus.org/">old</a>'
            '<nav class="sp-nav">old menu</nav><a class="sp-login" href="x">Log In</a></div></div>')


def make_site(tmp: Path, config: dict, page: str = None) -> Path:
    site = tmp / "site-repo"
    (site / "site").mkdir(parents=True)
    (site / "site" / "index.html").write_text(page or f"<html><body>{OLD_BAND}<main>Hi</main></body></html>")
    (site / "site" / "stemedplus-theme.css").write_text("/* old */")
    (site / apply.CONFIG).write_text(json.dumps(config))
    return site


class MenuTests(unittest.TestCase):
    def test_menu_is_valid_and_lists_every_site(self):
        menu = sp_bar.load_menu()
        urls = [s["url"] for item in menu["items"] for s in item.get("submenu", [])]
        urls += [s["url"] for item in menu["items"] for g in item.get("groups", []) for s in g["links"]]
        for site in ("stemed-funding", "STEMEd-Digest", "stemed-deadlines", "stemed-professional-development",
                     "stemed-collaborators", "stemed-conferences", "stem-ed-research-programs"):
            self.assertTrue(any(site in u for u in urls), site)

    def test_band_marks_the_current_site(self):
        band = sp_bar.bar(FUNDING)
        self.assertIn(f'href="{FUNDING}" aria-current="page"', band)
        self.assertIn('sp-here"', band)
        self.assertEqual(band.count('aria-current="page"'), 1)

    def test_find_is_one_grouped_panel(self):
        band = sp_bar.bar(FUNDING)
        self.assertIn('class="sp-has sp-has-mega sp-here"', band)
        self.assertIn('<button type="button" class="sp-label" aria-haspopup="true">Find</button>', band)
        for heading in ("Careers &amp; Learning", "Research &amp; Funding", "People &amp; Communities", "Library"):
            self.assertIn(f'<p class="sp-head">{heading}</p>', band)
        self.assertIn('<li class="sp-btn"><a href="https://stemedplus.org/join-stemed/" data-goatcounter-click="menu-join">Join STEMEd+</a></li>', band)

    def test_group_without_heading_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "menu.json"
            menu = sp_bar.load_menu()
            menu["items"] = [{"label": "Find", "groups": [{"links": [{"label": "A", "url": "https://a.org/"}]}]}]
            bad.write_text(json.dumps(menu))
            with self.assertRaises(ValueError):
                sp_bar.load_menu(bad)

    def test_bad_menu_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "menu.json"
            bad.write_text(json.dumps({"login": "https://x", "items": [{"label": "A", "url": "http://insecure"}]}))
            with self.assertRaises(ValueError):
                sp_bar.load_menu(bad)


class ApplyTests(unittest.TestCase):
    def test_updates_band_and_existing_assets_only(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"asset_dirs": ["site"], "bars": [{"file": "site/index.html", "current": FUNDING}]})
            self.assertEqual(apply.main(["apply.py", str(site)]), 0)
            page = (site / "site" / "index.html").read_text()
            self.assertIn(sp_bar.bar(FUNDING), page)
            self.assertIn("<main>Hi</main>", page)
            self.assertEqual((site / "site" / "stemedplus-theme.css").read_bytes(),
                             (apply.ASSETS / "stemedplus-theme.css").read_bytes())
            self.assertFalse((site / "site" / "manrope.woff").exists())

    def test_custom_logo_path(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"bars": [{"file": "site/index.html", "logo": "{root}assets/logo.png"}]})
            apply.main(["apply.py", str(site)])
            self.assertIn('src="{root}assets/logo.png"', (site / "site" / "index.html").read_text())

    def test_problem_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"asset_dirs": ["site"],
                                       "bars": [{"file": "site/index.html"}, {"file": "site/missing.html"}]})
            before = (site / "site" / "index.html").read_text()
            self.assertEqual(apply.main(["apply.py", str(site)]), 1)
            self.assertEqual((site / "site" / "index.html").read_text(), before)
            self.assertEqual((site / "site" / "stemedplus-theme.css").read_text(), "/* old */")

    def test_file_without_band_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"bars": [{"file": "site/index.html"}]}, page="<html>no band</html>")
            self.assertEqual(apply.main(["apply.py", str(site)]), 1)

    def test_runs_as_a_script(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"bars": [{"file": "site/index.html"}]})
            run = subprocess.run([sys.executable, str(ROOT / "apply.py"), str(site)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("updated site/index.html", run.stdout)


class FooterTests(unittest.TestCase):
    def test_footer_matches_stemedplus_org(self):
        foot = sp_bar.footer()
        self.assertTrue(foot.startswith('<footer class="sp-footer">'))
        for text in ("Knowledge Commons", "OAC-2226271", "DRL-2321946", "OAC-2531819", "Jenison Fund"):
            self.assertIn(text, foot)

    def test_board_footer_says_updates_take_up_to_24_hours(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING}]})
            self.assertEqual(apply.main(["apply.py", str(site)]), 0)
            html = (site / "site" / "index.html").read_text()
            self.assertIn('class="sp-refresh"', html)
            self.assertIn("up to 24 hours", html)
            for ch in "{}`'\\":
                self.assertNotIn(ch, sp_bar.footer(note=sp_bar.REFRESH_NOTE))

    def test_refresh_note_can_be_left_off_or_reworded(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING, "refresh_note": False}]})
            self.assertEqual(apply.main(["apply.py", str(site)]), 0)
            self.assertNotIn("sp-refresh", (site / "site" / "index.html").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING, "refresh_note": "Cards update overnight."}]})
            self.assertEqual(apply.main(["apply.py", str(site)]), 0)
            self.assertIn("Cards update overnight.", (site / "site" / "index.html").read_text())

    def test_plain_footer_has_no_note(self):
        self.assertNotIn("sp-refresh", sp_bar.footer())

    def test_footer_counts_visits_once(self):
        foot = sp_bar.footer()
        self.assertEqual(foot.count("stemedplus.goatcounter.com/count"), 1)
        self.assertTrue(foot.endswith("</script></footer>"))
        for ch in "{}`'\\":
            self.assertNotIn(ch, foot)

    def test_footer_is_added_once_below_the_page_and_then_refreshed(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = f"<html><body>{OLD_BAND}<main>Hi</main><footer>Site footer</footer></body></html>"
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING}]}, page)
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            html = (site / "site" / "index.html").read_text()
            self.assertEqual(html.count('class="sp-footer"'), 1)
            self.assertLess(html.index("Site footer"), html.index('class="sp-footer"'))
            self.assertLess(html.index('class="sp-footer"'), html.index("</body>"))

    def test_footer_can_be_left_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING, "footer": False}]})
            apply.main(["apply", str(site)])
            self.assertNotIn("sp-footer", (site / "site" / "index.html").read_text())

    def test_page_without_body_end_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING}]},
                             f"<html><body>{OLD_BAND}<main>Hi</main>")
            before = (site / "site" / "index.html").read_text()
            self.assertEqual(apply.main(["apply", str(site)]), 1)
            self.assertEqual((site / "site" / "index.html").read_text(), before)

    def test_python_template_that_would_break_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "build.py", "current": FUNDING}]})
            src = f"BAR = '{OLD_BAND}'\nPAGE = [\"<main>\", \"</body>\"]\n"
            (site / "build.py").write_text(src)
            self.assertEqual(apply.main(["apply", str(site)]), 1)
            self.assertEqual((site / "build.py").read_text(), src)

    def test_python_template_footer_slot_is_filled(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "build.py", "current": FUNDING}]})
            (site / "build.py").write_text(f"BAR = '{OLD_BAND}'\nFOOT = '<footer class=\"sp-footer\"></footer>'\n"
                                           "PAGE = [\"<main>\", FOOT, \"</body>\"]\n")
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            namespace = {}
            exec((site / "build.py").read_text(), namespace)
            self.assertIn("OAC-2226271", namespace["FOOT"])



class LoginSpellingTests(unittest.TestCase):
    def test_band_is_found_with_either_login_spelling(self):
        import apply
        for label in ("Log in", "Log In"):
            page = f'<div class="sp-bar"><div class="sp-in">x</nav><a class="sp-login" href="y">{label}</a></div></div>'
            self.assertTrue(apply.BAND.search(page), label)


class KnowledgeCommonsLinks(unittest.TestCase):
    def test_open_in_a_new_tab_and_library_links_stay_on_stemedplus(self):
        import re
        import sp_bar
        band = sp_bar.bar()
        for href, attrs in re.findall(r'<a href="([^"]+)"([^>]*)>', band):
            if re.match(r"https?://([a-z0-9-]+\.)*hcommons\.org", href):
                self.assertIn('target="_blank"', attrs, href)
        self.assertIn('href="https://stemedplus.org/library/"', band)
        self.assertIn('href="https://stemedplus.github.io/stemed-start-here/add-a-work/"', band)
        self.assertNotIn("stemedplus.org/deposit", band)   # the deposit tool is offline
        self.assertNotIn("works.hcommons.org/collections/stemedplus", band)
        for name in ("menu-join", "menu-library", "menu-add-works"):
            self.assertIn(f'data-goatcounter-click="{name}"', band)


if __name__ == "__main__":
    unittest.main()


class IconTests(unittest.TestCase):
    def test_icon_is_added_once_to_the_head_and_then_refreshed(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = f"<html><head><title>T</title></head><body>{OLD_BAND}<main>Hi</main></body></html>"
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html", "current": FUNDING}]}, page)
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            html = (site / "site" / "index.html").read_text()
            self.assertEqual(html.count('rel="icon"'), 1)
            self.assertLess(html.index('rel="icon"'), html.index("</head>"))
            self.assertIn("data:image/png;base64,", html)

    def test_old_icon_is_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = f'<html><head><link rel="icon" href="old.ico"></head><body>{OLD_BAND}</body></html>'
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html"}]}, page)
            apply.main(["apply", str(site)])
            html = (site / "site" / "index.html").read_text()
            self.assertNotIn("old.ico", html)
            self.assertEqual(html.count('rel="icon"'), 1)

    def test_page_without_head_is_left_without_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html"}]})
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            self.assertNotIn('rel="icon"', (site / "site" / "index.html").read_text())

    def test_icon_files_get_the_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html"}], "icon_files": ["site/board.html"]})
            (site / "site" / "board.html").write_text("<html><head><title>B</title></head><body></body></html>")
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            self.assertEqual((site / "site" / "board.html").read_text().count('rel="icon"'), 1)

    def test_icon_file_without_head_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = make_site(Path(tmp), {"bars": [{"file": "site/index.html"}], "icon_files": ["site/board.html"]})
            (site / "site" / "board.html").write_text("<p>no head</p>")
            before = (site / "site" / "index.html").read_text()
            self.assertEqual(apply.main(["apply", str(site)]), 1)
            self.assertEqual((site / "site" / "index.html").read_text(), before)

    def test_icon_tag_fits_in_code_templates(self):
        tag = sp_bar.icon()
        for ch in "{}`'\\":
            self.assertNotIn(ch, tag)



class ShareTests(unittest.TestCase):
    PAGE = ('<html><head><title>STEMEd+ Funding &amp; Awards</title>'
            '<meta name="description" content="Grants for STEM+ education."></head>'
            f'<body>{OLD_BAND}<main>Hi</main></body></html>')

    def test_bar_page_gets_share_tags_once(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"bars": [{"file": "site/index.html", "current": FUNDING}]}, self.PAGE)
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            page = (site / "site" / "index.html").read_text()
            self.assertEqual(page.count("<!-- sp-share -->"), 1)
            self.assertIn('<meta property="og:title" content="STEMEd+ Funding &amp; Awards">', page)
            self.assertIn('<meta property="og:description" content="Grants for STEM+ education.">', page)
            self.assertIn(f'<meta property="og:url" content="{FUNDING}">', page)
            self.assertIn('home/share/stemed-funding.png"', page)
            self.assertIn('<meta name="twitter:card" content="summary_large_image">', page)
            self.assertLess(page.index("<!-- /sp-share -->"), page.index("</head>"))

    def test_other_pages_add_their_file_name_and_unknown_sites_use_the_default_picture(self):
        seo = share.load_seo()
        self.assertEqual(share.page_url(FUNDING, "site/publish.html"), FUNDING + "publish.html")
        self.assertEqual(share.page_url(FUNDING, "pkg/page.py"), "")
        self.assertTrue(share.image_for("https://stemedplus.github.io/STEMEd-Digest/", seo).endswith("stemed-digest.png"))
        self.assertTrue(share.image_for("https://example.org/", seo).endswith(seo["default_image"] + ".png"))

    def test_page_without_title_is_left_without_share_tags(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"bars": [{"file": "site/index.html", "current": FUNDING}]},
                             f"<html><head></head><body>{OLD_BAND}</body></html>")
            self.assertEqual(apply.main(["apply", str(site)]), 0)
            self.assertNotIn("sp-share", (site / "site" / "index.html").read_text())

    def test_listed_share_page_without_head_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            site = make_site(Path(d), {"bars": [{"file": "site/index.html", "current": FUNDING}],
                                       "share": [{"file": "site/stemedplus-theme.css"}]}, self.PAGE)
            before = (site / "site" / "index.html").read_text()
            self.assertEqual(apply.main(["apply", str(site)]), 1)
            self.assertEqual((site / "site" / "index.html").read_text(), before)


class SitemapTests(unittest.TestCase):
    def test_lists_pages_but_not_hidden_or_redirect_pages(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "m").mkdir()
            page = "<html><head><title>T</title></head></html>"
            for name in ("index.html", "publish.html", "m/index.html", "m/a&b.html"):
                (out / name).write_text(page)
            (out / "draft.html").write_text('<title>D</title><meta name="robots" content="noindex">')
            (out / "old.html").write_text('<title>O</title><meta http-equiv="refresh" content="0; url=new.html">')
            (out / "fragment.html").write_text('<nav>jobs by discipline</nav>')
            self.assertEqual(sitemap.main(["sitemap", str(out), "https://stemedplus.github.io/x"]), 0)
            xml = (out / "sitemap.xml").read_text()
            for loc in ("https://stemedplus.github.io/x/</loc>", "x/publish.html</loc>", "x/m/</loc>", "x/m/a&amp;b.html"):
                self.assertIn(loc, xml)
            self.assertNotIn("draft", xml)
            self.assertNotIn("old.html", xml)
            self.assertNotIn("fragment", xml)


class WordPressSnippetTests(unittest.TestCase):
    """The snippets pasted into stemedplus.org (RUNBOOK.md, "Profile prompt for signed-in members")."""

    def test_swap_rule_hides_each_class_from_the_other_audience(self):
        css = (ROOT / "wordpress" / "signed-in-swap.html").read_text(encoding="utf-8")
        self.assertIn("body:not(.logged-in) .sp-members-only { display: none !important; }", css)
        self.assertIn("body.logged-in .sp-visitors-only { display: none !important; }", css)

    def test_banner_is_for_members_and_links_the_profile_helper(self):
        banner = (ROOT / "wordpress" / "welcome-banner.html").read_text(encoding="utf-8")
        self.assertIn('class="sp-members-only"', banner)
        self.assertIn("https://stemedplus.github.io/stemed-start-here/profile-helper/", banner)
        self.assertNotIn("<script", banner)
