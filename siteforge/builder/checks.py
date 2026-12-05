# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""Static checks on a built site folder. Each problem is one readable line; an empty list means the site passed."""
import re
from html.parser import HTMLParser
from pathlib import Path

EXTERNAL = ("http:", "https:", "//")
SKIP = EXTERNAL + ("data:", "mailto:", "tel:", "#")
CSS_URL = re.compile(r'url\("(?!data:)([^"]+)"\)')


class _Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.h1 = 0
        self.ids = set()
        self.anchors = set()
        self.files = []
        self.problems = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        href = a.get("href") or ""
        if href.startswith("#") and len(href) > 1:
            self.anchors.add(href[1:])
        elif tag == "a" and href.endswith(".html") and not href.startswith(SKIP):
            self.files.append(href)

        if tag == "h1":
            self.h1 += 1
        elif tag == "img":
            if not (a.get("alt") or "").strip():
                self.problems.append(f"<img src=\"{a.get('src')}\"> has no alt text")
            self.files.append(a.get("src") or "")
        elif tag == "video":
            self.files += [a.get("src") or ""] + ([a["poster"]] if "poster" in a else [])
        elif tag == "source" and "srcset" in a:
            self.files.append(a["srcset"])
        elif tag == "script" and a.get("src"):
            if a["src"].startswith(EXTERNAL):
                self.problems.append(f"external script: {a['src']}")
            self.files.append(a["src"])
        elif tag == "link" and href:
            if a.get("rel") == "stylesheet" and href.startswith(EXTERNAL):
                self.problems.append(f"external stylesheet: {href}")
            if a.get("rel") in ("stylesheet", "icon", "preload"):
                self.files.append(href)


def check_site(site_dir: Path) -> list[str]:
    """Every page in the site folder; problems on a page other than index.html name it."""
    problems = []
    for page in sorted(site_dir.glob("*.html"), key=lambda p: p.name != "index.html"):
        scan = _Scan()
        scan.feed(page.read_text(encoding="utf-8"))
        found = list(scan.problems)
        if page.name == "index.html":
            for css in (site_dir / "css" / "style.css", site_dir / "css" / "creative.css"):
                if css.is_file():
                    scan.files += [f"css/{url}" for url in CSS_URL.findall(css.read_text(encoding="utf-8"))]
        if scan.h1 != 1:
            found.append(f"page has {scan.h1} <h1> elements, expected exactly 1")
        for ref in scan.files:
            if not ref:
                found.append("empty src/href")
            elif not ref.startswith(SKIP) and not (site_dir / ref.split("#")[0].split("?")[0]).is_file():
                found.append(f"missing file: {ref}")
        for anchor in sorted(scan.anchors - scan.ids):
            found.append(f"link to #{anchor} but no element has that id")
        problems += found if page.name == "index.html" else [f"{page.name}: {p}" for p in found]
    return problems
