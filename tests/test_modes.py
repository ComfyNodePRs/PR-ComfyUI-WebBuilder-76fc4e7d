# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import colorsys
import json

import pytest

from siteforge.builder.export import complete_images, write_manifest
from siteforge.builder.render import render_site, restyle
from siteforge.schemas.plan import Colors, Palette, Plan, contrast

BLOSSOM = Colors(bg="#fbf4f6", surface="#ffffff", primary="#d9467a", accent="#7a9a5b", text="#2b1c24", muted="#7a6470")
NIGHT = Colors(bg="#1a1020", surface="#261a2e", primary="#ff8fb8", accent="#c8a2ff", text="#f6eaf0", muted="#b9a6b3")


def hue(c: str) -> float:
    return colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0]


@pytest.mark.parametrize("colors", [BLOSSOM, NIGHT])
def test_the_other_mode_keeps_the_hues_and_the_contrast(colors):
    other = colors.flipped()
    assert other.dark != colors.dark and other.flipped().dark == colors.dark
    assert abs(hue(other.bg) - hue(colors.bg)) < .02
    assert contrast(other.text, other.bg) >= 4.5 and contrast(other.text, other.surface) >= 4.5
    assert contrast(other.muted, other.bg) >= 4.5
    assert contrast(other.primary, other.bg) >= 3 and contrast(other.accent, other.bg) >= 3


def themed(plan_data, start="system"):
    plan_data["site"]["theme"] |= {"palettes": [{"name": "Hanami Dawn", "colors": BLOSSOM.model_dump()},
                                                 {"name": "Night Sakura", "colors": NIGHT.model_dump()}],
                                   "colors": BLOSSOM.model_dump(), "start": start}
    return Plan.model_validate(plan_data)


@pytest.mark.parametrize("start, default", [("system", "@media (prefers-color-scheme: dark) { :root:not([data-theme]) {"),
                                            ("dark", "\n:root:not([data-theme]) {"), ("light", None)])
def test_site_ships_both_modes_and_a_toggle(plan_data, tmp_path, start, default):
    plan = themed(plan_data, start)
    site_dir = tmp_path / "site"
    render_site(plan, complete_images(plan, [], site_dir), site_dir)
    css = (site_dir / "css" / "style.css").read_text(encoding="utf-8")
    dark = BLOSSOM.flipped()
    assert f'[data-theme="light"] {{\n  --bg: {BLOSSOM.bg};' in css and f'[data-theme="dark"] {{\n  --bg: {dark.bg};' in css
    assert ("color-scheme: dark" in css) and ("prefers-color-scheme: dark) { :root" in css) == (start == "system")
    if default:
        assert f"{default}\n  --bg: {dark.bg};" in css
    html = (site_dir / "index.html").read_text(encoding="utf-8")
    assert '<button class="mode-toggle" type="button" aria-pressed="false" aria-label="Dark mode">' in html
    assert 'localStorage.getItem("siteforge-theme")' in html and f'data-start="{start}"' in html
    assert f'<meta name="theme-color" content="{dark.bg}" media="(prefers-color-scheme: dark)">' in html
    privacy = (site_dir / "privacy.html").read_text(encoding="utf-8")
    assert 'localStorage.getItem("siteforge-theme")' in privacy


def test_picking_a_palette_and_start_mode_rebuilds_the_run(plan_data, tmp_path):
    plan = themed(plan_data)
    run_dir = tmp_path / "blossom-20260101-000000"
    site_dir = run_dir / "site"
    images = complete_images(plan, [], site_dir)
    (run_dir / "plan.json").write_text(plan.model_dump_json(), encoding="utf-8")
    write_manifest(run_dir, images)
    render_site(plan, images, site_dir)

    restyle(run_dir, palette=1, start="dark")
    saved = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))["site"]["theme"]
    assert Colors(**saved["colors"]) == plan.site.theme.palettes[1].colors and saved["start"] == "dark"
    css = (site_dir / "css" / "style.css").read_text(encoding="utf-8")
    assert f'[data-theme="dark"] {{\n  --bg: {NIGHT.bg};' in css and f'[data-theme="light"] {{\n  --bg: {NIGHT.flipped().bg};' in css


def test_old_plans_without_palettes_still_build(plan, built_site):
    site_dir, _ = built_site
    assert plan.site.theme.palettes == [] and plan.site.theme.start == "system"
    assert '[data-theme="dark"]' in (site_dir / "css" / "style.css").read_text(encoding="utf-8")
    assert Palette(name="x", colors=BLOSSOM).colors.dark is False
