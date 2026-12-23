"""The green STEMEd+ Commons band at the top of every STEMEd+ site, and the footer at the bottom.

The band carries the STEMEd+ Commons menu (Start here, Find, Build, Share, About, Join) so the GitHub
Pages sites look like part of stemedplus.org. The menu itself is in menu.json; change it there and every
site picks it up on its next build. An item can be a link; a link or label with a "submenu" list; a label
with "groups" (headed lists, shown together in one wide panel, as Find is); or a link with "button": true.

The footer copies stemedplus.org's footer (what STEMEd+ Commons is, and its NSF and MSU support);
its text is the "footer" entry of menu.json. The footer also carries the GoatCounter visit counter
(stemedplus.goatcounter.com): cookieless and anonymous, so every board's visits are counted in one place.

The band needs no JavaScript: submenus open on hover or keyboard focus (with an invisible bridge and a short grace
period, so moving the pointer down into a panel doesn't close it), and on narrow screens
a "Menu" button (a checkbox and its label) opens the whole menu as a list.

    python sp_bar.py [current-url] [logo-path]     # print the band's HTML
    python sp_bar.py --footer                      # print the footer's HTML
"""
import base64
import html
import json
import re
import sys
from pathlib import Path

MENU_FILE = Path(__file__).with_name("menu.json")
ICON_FILE = Path(__file__).parent / "icon" / "stemedplus-icon-64.png"
# Anonymous, cookieless visit counting for every board (dashboard: https://stemedplus.goatcounter.com).
# Double quotes only: sites put the footer inside code templates (see load_menu).
GOATCOUNTER = ('<script data-goatcounter="https://stemedplus.goatcounter.com/count" '
               'async src="https://gc.zgo.at/count.js"></script>')
#: Menu links whose clicks are counted in GoatCounter (as events with these names).
MENU_CLICKS = {
    "https://stemedplus.org/join-stemed": "menu-join",
    "https://stemedplus.org/library": "menu-library",
    "https://stemedplus.github.io/stemed-start-here/add-a-work": "menu-add-works",
}
CHEVRON = ('<svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true">'
           '<path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg>')


def load_menu(path: Path = MENU_FILE) -> dict:
    """Read menu.json and check its shape; raise ValueError if it is not usable."""
    menu = json.loads(Path(path).read_text(encoding="utf-8"))
    if not str(menu.get("login", "")).startswith("https://"):
        raise ValueError("menu.json: login must be an https:// URL")
    items = menu.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("menu.json: items must be a non-empty list")
    def check(entry, url_required=True):
        url = entry.get("url")
        if not entry.get("label") or (url is None and url_required) or (url is not None and not str(url).startswith("https://")):
            raise ValueError(f"menu.json: every item needs a label and an https:// url: {entry!r}")

    for item in items:
        opens = bool(item.get("submenu") or item.get("groups"))
        check(item, url_required=not opens)       # a label that only opens a menu needs no page of its own
        for entry in item.get("submenu", []):
            check(entry)
        for group in item.get("groups", []):
            if not group.get("heading") or not group.get("links"):
                raise ValueError(f"menu.json: every group needs a heading and links: {group!r}")
            for entry in group["links"]:
                check(entry)
    footer = menu.get("footer")
    if not isinstance(footer, str) or not footer.strip():
        raise ValueError("menu.json: footer must be the footer's HTML")
    if any(ch in footer for ch in "{}`'\\"):
        raise ValueError("menu.json: footer must not contain { } ` ' or \\ (sites put it inside code templates)")
    for href in re.findall(r'href="([^"]*)"', footer):
        if not href.startswith("https://"):
            raise ValueError(f"menu.json: footer links must be https:// URLs: {href!r}")
    return menu


def icon() -> str:
    """The browser-tab icon (white S+ on STEMEd+ green) as a <link> tag, with the image inside it."""
    data = base64.b64encode(ICON_FILE.read_bytes()).decode("ascii")
    return f'<link rel="icon" type="image/png" sizes="64x64" href="data:image/png;base64,{data}">'


# The line a board adds above the footer text, so people know when their changes will show.
# It goes on the GitHub Pages boards only (apply.py), not on stemedplus.org or members' sites.
REFRESH_NOTE = ("STEMEd+ boards update once a day, so new listings and changes "
                "can take up to 24 hours to appear.")


def footer(menu: dict = None, note: str = "") -> str:
    """The STEMEd+ Commons footer's HTML, as on stemedplus.org, with an optional note line above it."""
    menu = menu or load_menu()
    first = f'<p class="sp-refresh">{html.escape(note, quote=False)}</p>' if note else ""
    return f'<footer class="sp-footer"><div class="sp-fin">{first}<p>{menu["footer"]}</p></div>{GOATCOUNTER}</footer>'


def bar(current: str = "", logo: str = "stemedplus-commons-logo-white.png", menu: dict = None) -> str:
    """The band's HTML. ``current`` is this site's URL; its menu item is marked as the current page."""
    menu = menu or load_menu()
    e = html.escape

    def a(label, url, new_tab=False):
        # Knowledge Commons pages open in a new tab, so the STEMEd+ page stays open behind them.
        new_tab = new_tab or bool(re.match(r"https?://([a-z0-9-]+\.)*hcommons\.org(/|$)", url))
        cur = ' aria-current="page"' if current and url == current else ""
        click = MENU_CLICKS.get(url.rstrip("/"))
        cur += f' data-goatcounter-click="{click}"' if click else ""
        tab = ' target="_blank" rel="noopener"' if new_tab else ""
        sr = '<span class="sp-sr"> (opens in a new tab)</span>' if new_tab else ""
        return f'<a href="{e(url)}"{cur}{tab}>{e(label)}{sr}</a>'

    def top(item, here):
        """The top-level entry: a link, or (for a label with no page) a button that opens its menu."""
        if item.get("url"):
            return a(item["label"], item["url"])
        return f'<button type="button" class="sp-label" aria-haspopup="true">{e(item["label"])}</button>'

    items = []
    for item in menu["items"]:
        sub = item.get("submenu", [])
        groups = item.get("groups", [])
        if groups:
            links = [s for g in groups for s in g["links"]]
            here = any(current and s["url"] == current for s in links)
            cols = "".join(f'<div class="sp-group"><p class="sp-head">{e(g["heading"])}</p><ul>'
                           + "".join(f"<li>{a(s['label'], s['url'], s.get('new_tab', False))}</li>" for s in g["links"]) + "</ul></div>"
                           for g in groups)
            wide = len(groups) >= 4          # Find: a full-width panel; About: three columns; Share: two; Build: one
            size = "" if wide else {1: " sp-mega-small sp-mega-one", 3: " sp-mega-small sp-mega-three"}.get(len(groups), " sp-mega-small")
            items.append(f'<li class="sp-has{" sp-has-mega" if wide else ""}{" sp-here" if here else ""}">{top(item, here)}{CHEVRON}'
                         f'<div class="sp-sub sp-mega{size}">{cols}</div></li>')
        elif sub:
            here = any(current and s["url"] == current for s in sub)
            subs = "".join(f"<li>{a(s['label'], s['url'])}</li>" for s in sub)
            items.append(f'<li class="sp-has{" sp-here" if here else ""}">{top(item, here)}{CHEVRON}'
                         f'<ul class="sp-sub">{subs}</ul></li>')
        elif item.get("button"):
            items.append(f'<li class="sp-btn">{a(item["label"], item["url"])}</li>')
        else:
            items.append(f"<li>{a(item['label'], item['url'])}</li>")
    return (
        '<div class="sp-bar"><div class="sp-in">'
        f'<a class="sp-logo" href="https://stemedplus.org/"><img src="{logo}" alt="STEMEd+ Commons home" width="263" height="91"></a>'
        '<input type="checkbox" id="sp-menu-toggle" class="sp-toggle">'
        '<label for="sp-menu-toggle" class="sp-burger"><span class="sp-burger-icon" aria-hidden="true"></span>Menu</label>'
        f'<nav class="sp-nav" aria-label="STEMEd+ Commons"><ul class="sp-top">{"".join(items)}</ul></nav>'
        f'<a class="sp-login" href="{e(menu["login"])}">Log in</a>'
        '</div></div>'
    )


if __name__ == "__main__":
    print(footer() if sys.argv[1:] == ["--footer"] else bar(*sys.argv[1:]))
