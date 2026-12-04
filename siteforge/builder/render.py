# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import shutil
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup
from PIL import Image

from ..schemas.creative import Creative
from ..schemas.manifest import ManifestImage, ManifestLogo, ManifestVideo
from .creative import check_creative
from .logo import logo_colors
from .export import read_manifest, write_manifest, zip_path, zip_site
from ..schemas.plan import Colors, Effects, Plan, Privacy, contrast, readable

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
# Shared markup, runtime and layout; a template folder overrides any of it and adds theme.css.j2.
BASE_DIR = TEMPLATES_DIR / "_base"
FONTS_DIR = TEMPLATES_DIR / "_fonts"
VENDOR_DIR = TEMPLATES_DIR / "_vendor"
PRIVACY_DIR = TEMPLATES_DIR / "_privacy"  # the privacy policy text, one file per language

STATIC_FONTS = {"DM Serif Display"}  # every other bundled family is a variable font
SERIF = {"Playfair Display", "DM Serif Display", "Fraunces", "Cormorant Garamond"}
STACKS = {"serif": 'Georgia, "Times New Roman", serif', "mono": 'ui-monospace, "Cascadia Code", Consolas, monospace',
          "sans": 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'}
UNICODE_RANGES = {
    "latin": "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, "
             "U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD",
    "latin-ext": "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, "
                 "U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF",
}


def ink(colors: Colors) -> dict:
    """Text colours derived from the palette: primary and accent readable as small text, and the label colour for
    primary buttons."""
    grounds = (colors.bg, colors.surface)
    labels = (colors.bg, colors.text, "#ffffff", "#000000")
    on_primary = next((c for c in labels if contrast(c, colors.primary) >= 4.5), max(labels, key=lambda c: contrast(c, colors.primary)))
    return {"primary": readable(colors.primary, grounds, colors.text), "accent": readable(colors.accent, grounds, colors.text),
            "on_primary": on_primary}


def font_faces(plan: Plan) -> list[dict]:
    families = dict.fromkeys((plan.site.theme.fonts.heading, plan.site.theme.fonts.body))
    return [{"family": f, "slug": f.lower().replace(" ", "-"), "weight": "400" if f in STATIC_FONTS else "100 900",
             "files": {subset: f"{f.lower().replace(' ', '-')}-{subset}.woff2" for subset in UNICODE_RANGES}} for f in families]


def _stack(family: str) -> str:
    return STACKS["serif" if family in SERIF else "mono" if family == "JetBrains Mono" else "sans"]


def bundled_privacy(language: str) -> Privacy | None:
    """The bundled privacy policy for a language code such as pt-BR: that exact code, else its base language."""
    for code in dict.fromkeys((language.lower(), language.split("-")[0].lower())):
        if (path := PRIVACY_DIR / f"{code}.json").is_file():
            return Privacy.model_validate_json(path.read_text(encoding="utf-8"))
    return None


def _copy_assets(site_dir: Path, fonts: list[dict], html: str):
    """Bundle the page's fonts and the libraries it references, each with its licence, replacing earlier copies."""
    for folder in ("fonts", "vendor"):
        shutil.rmtree(site_dir / folder, ignore_errors=True)
        (site_dir / folder).mkdir(parents=True)
    for f in fonts:
        for name in (*f["files"].values(), f"{f['slug']}-LICENSE.txt"):
            shutil.copyfile(FONTS_DIR / name, site_dir / "fonts" / name)
    for path in VENDOR_DIR.iterdir():
        if f"vendor/{path.name}" in html:
            licence = f"{path.name.split('.')[0].split('-')[0]}-LICENSE.txt"
            for name in (path.name, licence):
                shutil.copyfile(VENDOR_DIR / name, site_dir / "vendor" / name)


def render_site(plan: Plan, images: list[ManifestImage], site_dir: Path, video: ManifestVideo | None = None,
                creative: Creative | None = None, logo: ManifestLogo | None = None) -> str:
    """Write index.html, privacy.html, css/style.css, js/main.js, favicon.svg, fonts/ and vendor/ into site_dir, plus
    css/creative.css when creative sections replace template ones. Images, video and logo must already be there."""
    img = {m.slot_id: {"src": m.file, "alt": plan.slot(m.slot_id).alt, "width": m.width, "height": m.height} for m in images}
    missing = sorted({i.id for i in plan.images} - img.keys())
    if missing:
        raise ValueError(f"no image file for slot(s): {', '.join(missing)}")

    sections = {}
    if creative:
        sections, problems = check_creative(creative, plan, images)
        if problems:
            raise ValueError("creative sections fail the checks:\n" + "\n".join(problems))

    env = Environment(
        loader=FileSystemLoader([TEMPLATES_DIR / plan.site.template, BASE_DIR]),
        autoescape=lambda name: name.endswith((".html.j2", ".svg.j2")),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    theme = plan.site.theme
    fonts = font_faces(plan)
    today = date.today()
    privacy = plan.privacy or bundled_privacy(plan.site.language) or bundled_privacy("en")
    updated = privacy.updated.replace("{month}", privacy.months[today.month - 1]).replace("{day}", str(today.day))
    modes = {mode: {"c": c, "ink": ink(c)} for mode, c in theme.modes().items()}
    # a logo drawn for one mode that vanishes on the other mode's background is shown inverted there
    logo_ink = logo and logo_colors(Image.open(site_dir / logo.file), 1)
    logo_flip = [mode for mode, m in modes.items() if logo_ink and contrast(logo_ink[0], m["c"].bg) < 2]
    ctx = {"plan": plan, "site": plan.site, "theme": theme, "fx": plan.site.effects, "img": img, "video": video, "logo": logo, "fonts": fonts,
           "modes": modes, "logo_flip": logo_flip,
           "year": today.year, "privacy": privacy, "updated": updated.replace("{year}", str(today.year)),
           "creative": {k: Markup(v) for k, v in sections.items()},
           "unicode_ranges": UNICODE_RANGES,
           "stacks": {f: _stack(f) for f in (theme.fonts.heading, theme.fonts.body)}}

    (site_dir / "css").mkdir(parents=True, exist_ok=True)
    (site_dir / "js").mkdir(parents=True, exist_ok=True)
    html = env.get_template("index.html.j2").render(ctx)
    (site_dir / "index.html").write_text(html, encoding="utf-8")
    (site_dir / "privacy.html").write_text(env.get_template("privacy.html.j2").render(ctx), encoding="utf-8")
    (site_dir / "css" / "style.css").write_text(env.get_template("style.css.j2").render(ctx), encoding="utf-8")
    if creative:
        (site_dir / "css" / "creative.css").write_text(creative.css.strip() + "\n", encoding="utf-8")
    else:
        (site_dir / "css" / "creative.css").unlink(missing_ok=True)
    (site_dir / "favicon.svg").write_text(env.get_template("favicon.svg.j2").render(ctx), encoding="utf-8")
    shutil.copyfile(BASE_DIR / "main.js", site_dir / "js" / "main.js")
    _copy_assets(site_dir, fonts, html)
    return html


def restyle(run_dir: Path, logo: int | None = None, palette: int | None = None, start: str | None = None,
            effects: Effects | None = None):
    """Switch a built run to candidate logo `logo`, palette `palette` of its theme, the start mode `start` and/or
    `effects`: re-render the pages from the saved plan.json, manifest.json and creative.json, and rewrite them and the ZIP.
    No LLM or image model runs."""
    manifest = read_manifest(run_dir)
    plan = Plan.model_validate_json((run_dir / "plan.json").read_text(encoding="utf-8"))
    theme = plan.site.theme
    if palette is not None:
        theme.colors = theme.palettes[palette].colors
    if start is not None:
        theme.start = start
    if effects is not None:
        theme.effects = effects
    chosen = manifest.logo if logo is None else manifest.logos[logo]
    creative_file = run_dir / "creative.json"
    creative = Creative.model_validate_json(creative_file.read_text(encoding="utf-8")) if creative_file.is_file() else None
    render_site(plan, manifest.images, run_dir / "site", manifest.video, creative, chosen)
    (run_dir / "plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    write_manifest(run_dir, manifest.images, manifest.video, chosen, manifest.logos)
    zip_site(run_dir / "site", zip_path(run_dir))
