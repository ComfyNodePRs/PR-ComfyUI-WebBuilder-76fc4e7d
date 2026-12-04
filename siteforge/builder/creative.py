# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""Checks for creative mode. LLM markup is parsed and rebuilt from an allowlist, so nothing the model writes reaches
the page unless it is a known tag, attribute and value; every problem is one line the model can fix."""
import html
import re
from html.parser import HTMLParser

from ..schemas.creative import Creative, redesignable
from ..schemas.manifest import ManifestImage
from ..schemas.plan import TARGET, Plan, StatItem, walk

TAGS = {"div", "p", "h2", "h3", "h4", "ul", "ol", "li", "figure", "figcaption", "blockquote", "span", "strong", "em",
        "b", "i", "a", "img", "br", "hr", "dl", "dt", "dd", "small", "cite", "article", "header", "aside"}
VOID = {"img", "br", "hr"}
# Page classes the markup may reuse; anything else is the model's own and starts with cv-, so it cannot restyle
# template elements by accident.
CLASSES = {"eyebrow", "section-title", "section-intro", "btn", "btn--primary",
           "btn--ghost", "btn--sm", "btn--lg", "panel", "cover", "ticks", "frame", "drift", "sr-only"}
NOT_COPY = {"type", "id", "icon", "image", "images", "image_side", "target", "prefix", "suffix"}
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
NUMBER = re.compile(r"-?\d+(\.\d+)?")
ATTRS = {
    "class": re.compile(r"[A-Za-z0-9_ -]+"),
    "style": re.compile(r"(\s*--[a-z][a-z0-9-]*:\s*-?\d+(\.\d+)?;?)+\s*"),  # numeric custom properties such as --i: 2
    "data-reveal": re.compile(r""),
    "data-parallax": re.compile(r""),
    "data-speed": NUMBER,
    "data-count": NUMBER,
    "data-decimals": re.compile(r"[0-3]"),
    "aria-hidden": re.compile(r"true"),
    "aria-label": re.compile(r"[^<>]+"),
}
FORBIDDEN_CSS = ("@import", "@font-face", "@charset", "expression(", "javascript:", "behavior:", "-moz-binding", "</")
CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")]*)['\"]?\s*\)")
GROUPING = ("@media", "@supports", "@container")
KEYFRAMES = re.compile(r"@(-webkit-)?keyframes\s+cv-[\w-]+")


class _Markup(HTMLParser):
    def __init__(self, files: dict[str, tuple[str, int, int]], ids: set[str]):
        super().__init__()
        self.files, self.ids = files, ids
        self.out, self.stack, self.problems, self.srcs = [], [], [], set()
        self.text, self.h2, self.counts = [], [], set()

    def handle_starttag(self, tag, attrs):
        if tag not in TAGS:
            self.problems.append(f"<{tag}> is not allowed")
            return
        kept = []
        for name, value in attrs:
            value = value or ""
            if name == "href" and tag == "a":
                target = value.removeprefix("#")
                if (target in self.ids if ":" not in target else TARGET.fullmatch(target)):
                    kept.append(("href", value if ":" in value else "#" + target))
                else:
                    self.problems.append(f'href="{value}" must be #<section id> or an http(s)/mailto/tel URL')
            elif tag == "img" and name in ("src", "alt"):
                kept.append((name, value))
            elif name == "class" and (bad := [c for c in value.split() if c not in CLASSES and not c.startswith("cv-")]):
                self.problems.append(f'class "{" ".join(bad)}": your own classes start with cv-')
            elif name in ATTRS and ATTRS[name].fullmatch(value):
                kept.append((name, value))
                if name == "data-count":
                    self.counts.add(float(value))
            else:
                self.problems.append(f'<{tag} {name}="{value}"> is not allowed')
        if tag == "img":
            a = dict(kept)
            if a.get("src") not in self.files:
                self.problems.append(f'<img src="{a.get("src")}"> is not one of the site images')
                return
            alt, width, height = self.files[a["src"]]
            self.srcs.add(a["src"])
            kept = [(k, v) for k, v in kept if k not in ("src", "alt")]
            kept += [("src", a["src"]), ("alt", a.get("alt", "").strip() or alt), ("width", str(width)), ("height", str(height)),
                     ("loading", "lazy"), ("decoding", "async")]
        self.out.append(f"<{tag}" + "".join(f' {k}="{html.escape(v)}"' if v else f" {k}" for k, v in kept) + ">")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in TAGS and tag not in VOID and self.stack and self.stack[-1] == tag:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in TAGS or tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.problems.append(f"</{tag}> does not close <{self.stack[-1]}>" if self.stack else f"</{tag}> has no opening tag")
            return
        self.stack.pop()
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        self.text.append(data)
        if "h2" in self.stack:
            self.h2.append(data)
        self.out.append(html.escape(data, quote=False))


def _norm(text: str) -> str:
    return " ".join(text.translate(QUOTES).split()).lower()


def _css_problems(css: str, ids: set[str], files: set[str]) -> list[str]:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    problems = [f"{bad} is not allowed in css" for bad in FORBIDDEN_CSS if bad in css.lower()]
    problems += [f'url({u}) must point to a site image as "../images/<file>"' for u in CSS_URL.findall(css)
                 if not u.startswith("../") or u[3:] not in files]
    scopes = tuple(f"#{i}" for i in sorted(ids))
    styled = set()

    def blocks(text: str):
        depth, start, prelude = 0, 0, ""
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    prelude, start = text[start:i].strip(), i + 1
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    problems.append("unbalanced } in css")
                    return
                if depth == 0:
                    yield prelude, text[start:i]
                    start = i + 1
        if depth:
            problems.append("unbalanced { in css")
        elif text[start:].strip():
            problems.append(f"css outside any rule: {text[start:].strip()[:60]}")

    def walk(text: str):
        for prelude, body in blocks(text):
            if prelude.startswith(GROUPING):
                walk(body)
            elif prelude.startswith("@"):
                if not KEYFRAMES.fullmatch(prelude):
                    problems.append(f"{prelude[:60]} is not allowed; only @media, @supports and @keyframes cv-<name>")
            else:
                for sel in prelude.split(","):
                    sel = sel.strip()
                    scope = next((s for s in scopes if sel == s or (sel.startswith(s) and not re.match(r"[\w-]", sel[len(s)]))), None)
                    if scope:
                        styled.add(scope)
                    else:
                        problems.append(f'selector "{sel}" must start with one of {", ".join(scopes)}')

    walk(css)
    problems += [f"{s[1:]}: the css has no rules for this section; style its markup in css" for s in scopes if s not in styled]
    return problems


def check_creative(creative: Creative, plan: Plan, images: list[ManifestImage]) -> tuple[dict[str, str], list[str]]:
    """Clean markup per section id, and every problem with the creative answer (empty when it can be used)."""
    files = {m.file: (plan.slot(m.slot_id).alt, m.width, m.height) for m in images}
    by_id = {s.id: s for s in plan.sections}
    allowed = redesignable(plan)
    problems, out = [], {}
    for cs in creative.sections:
        s = by_id.get(cs.section)
        if s not in allowed:
            problems.append(f"{cs.section}: only these sections can be redesigned: {', '.join(x.id for x in allowed)}")
            continue
        if cs.section in out:
            problems.append(f"{cs.section}: redesigned twice")
            continue
        parser = _Markup(files, set(by_id) | {"top"})
        parser.feed(cs.html)
        parser.close()
        found = [f"{cs.section}: {p}" for p in parser.problems]
        found += [f"{cs.section}: <{t}> is never closed" for t in reversed(parser.stack)]
        if s.heading and _norm(s.heading).replace(" ", "") not in _norm("".join(parser.h2)).replace(" ", ""):
            found.append(f'{cs.section}: keep the heading "{s.heading}" as an <h2>')
        text = _norm(" ".join(parser.text))
        found += [f'{cs.section}: keep this copy word for word: "{c}"' for name, c in walk(s)
                  if isinstance(c, str) and name not in NOT_COPY and c.strip() and _norm(c) not in text]
        found += [f'{cs.section}: show the number {v.value:g} as data-count="{v.value:g}"' for _, v in walk(s)
                  if isinstance(v, StatItem) and v.value not in parser.counts]
        own = {m.file for m in images if plan.slot(m.slot_id).section == s.id}
        found += [f'{cs.section}: use the image "{f}"' for f in sorted(own - parser.srcs)]
        problems += found
        out[cs.section] = "".join(parser.out)
    problems += _css_problems(creative.css, set(out), set(files))
    return out, problems
