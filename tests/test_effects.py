# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json

import pytest

from siteforge.builder.checks import check_site
from siteforge.builder.export import complete_images, write_manifest
from siteforge.builder.render import BASE_DIR, render_site, restyle
from siteforge.schemas.plan import BACKGROUNDS, CURSORS, IMAGE_EFFECTS, TEXT_EFFECTS, TEMPLATE_EFFECTS, Effects, Plan

BLOSSOM = Effects(background="petals", cursor="trail", images="kenburns", text="split")


def body_tag(html: str) -> str:
    return html[html.index("<body"):html.index(">", html.index("<body")) + 1]


@pytest.mark.parametrize("template", list(TEMPLATE_EFFECTS))
def test_plans_without_effects_keep_their_templates_look(plan_data, tmp_path, template):
    plan_data["site"]["template"] = template
    plan = Plan.model_validate(plan_data)
    assert plan.site.theme.effects is None
    html = render_site(plan, complete_images(plan, [], tmp_path), tmp_path)
    fx = TEMPLATE_EFFECTS[template]
    assert f'data-bg="{fx.background}" data-cursor="{fx.cursor}" data-images="{fx.images}" data-text="{fx.text}"' in body_tag(html)
    assert "starfield" not in html  # the stars are now the sci-fi template's default background


def test_site_carries_its_effects(plan_data, tmp_path):
    plan_data["site"]["theme"]["effects"] = BLOSSOM.model_dump()
    plan = Plan.model_validate(plan_data)
    html = render_site(plan, complete_images(plan, [], tmp_path), tmp_path)
    assert 'data-bg="petals" data-cursor="trail" data-images="kenburns" data-text="split"' in body_tag(html)
    css = (tmp_path / "css" / "style.css").read_text(encoding="utf-8")
    assert '[data-images="kenburns"]' in css and "@media (prefers-reduced-motion: no-preference) {\n  /* wipe" in css
    assert check_site(tmp_path) == []


def test_every_effect_option_has_an_implementation():
    js = (BASE_DIR / "main.js").read_text(encoding="utf-8")
    css = (BASE_DIR / "style.css.j2").read_text(encoding="utf-8")
    for attr, options in (("bg", BACKGROUNDS), ("cursor", CURSORS), ("images", IMAGE_EFFECTS), ("text", TEXT_EFFECTS)):
        for option in options:
            if option in ("none", "rise"):
                continue
            assert f'[data-{attr}="{option}"]' in css or f"{option}: {{" in js or f'"{option}"' in js, (attr, option)


def test_picking_effects_rebuilds_the_run(plan, tmp_path):
    run_dir = tmp_path / "blossom-20260101-000000"
    site_dir = run_dir / "site"
    images = complete_images(plan, [], site_dir)
    (run_dir / "plan.json").write_text(plan.model_dump_json(), encoding="utf-8")
    write_manifest(run_dir, images)
    render_site(plan, images, site_dir)

    restyle(run_dir, effects=BLOSSOM)
    assert json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))["site"]["theme"]["effects"] == BLOSSOM.model_dump()
    assert 'data-bg="petals"' in (site_dir / "index.html").read_text(encoding="utf-8")
