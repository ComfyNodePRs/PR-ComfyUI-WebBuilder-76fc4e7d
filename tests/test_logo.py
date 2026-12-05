# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json
import zipfile
from datetime import date

from PIL import Image, ImageDraw

from siteforge.builder.checks import check_site
from siteforge.builder.export import complete_images, read_manifest, write_manifest, zip_path
from siteforge.builder.logo import VARIANTS, cut_out, lines, logo_colors, logo_prompts, prototype_prompts, save_logo, save_logos
from siteforge.builder.render import PRIVACY_DIR, bundled_privacy, render_site, restyle
from siteforge.schemas.draft import PlanDraft
from siteforge.schemas.manifest import ManifestLogo
from siteforge.schemas.plan import Privacy, privacy_problems


def test_captions_are_ideogram_json_in_the_brand(plan):
    c = plan.site.theme.colors
    prompts = logo_prompts("Lunar Parks Service", ["a crescent moon", "a ringed planet"], c, "Space Grotesk", len(VARIANTS))
    assert [(w, h) for _, w, h in prompts] == [size for *_, size in VARIANTS]
    for (caption, w, h), (layout, symbol, _) in zip(prompts, VARIANTS):
        data = json.loads(caption)
        assert list(data) == ["aspect_ratio", "high_level_description", "compositional_deconstruction"]
        assert data["aspect_ratio"] == ("2:1" if w > h else "1:1")
        assert c.bg in data["compositional_deconstruction"]["background"]
        text = next(e for e in data["compositional_deconstruction"]["elements"] if e["type"] == "text")
        assert text["text"].replace("\n", " ") in ("Lunar Parks Service", "LUNAR PARKS SERVICE")
        assert "geometric sans-serif" in text["desc"] and " or " not in caption
    assert "ringed planet" in prompts[3][0] and "'LP'" in prompts[5][0]
    assert "first letter of the name" in logo_prompts("Nova", [], c, "Fraunces", 4)[0][0]


def test_a_logo_sketch_is_redrawn_in_the_brand_on_the_site_background(plan, tmp_path):
    c = plan.site.theme.colors
    prompts = prototype_prompts("Lunar Parks Service", c, "Fraunces", (1600, 600))
    assert [(w, h) for _, w, h in prompts] == [(1024, 512), (1024, 512), (1024, 1024), (1024, 512)]
    assert [(w, h) for _, w, h in prototype_prompts("Nova", c, "Fraunces", (800, 800))][::3] == [(1024, 1024)] * 2
    for text, *_ in prompts:
        assert text.startswith("Redraw this logo sketch") and "'Lunar Parks Service'" in text and "serif" in text
        assert all(color in text for color in (c.bg, c.primary, c.accent, c.text))
    assert len({text for text, *_ in prompts}) == 4  # one seed runs them all, so each needs its own words
    (tmp_path / "logos").mkdir()
    (tmp_path / "logos" / "logo-6.png").write_bytes(b"old")
    sketch = Image.new("RGB", (400, 200), c.bg)
    ImageDraw.Draw(sketch).ellipse((40, 40, 160, 160), fill="#7cc4ff")
    saved = save_logos([sketch, sketch], tmp_path)
    assert [s["file"] for s in saved] == ["logos/logo-1.png", "logos/logo-2.png"]
    assert sorted(f.name for f in (tmp_path / "logos").iterdir()) == ["logo-1.png", "logo-2.png"]


def test_long_names_break_at_the_middle_word():
    assert lines("Nova", True) == "Nova"
    assert lines("Lunar Parks Service", True) == "Lunar Parks\nService"
    assert lines("Trattoria Al Bacio", False) == "Trattoria\nAl Bacio"


def test_cut_out_unmixes_the_flat_background(tmp_path):
    img = Image.new("RGB", (400, 200), "#05070d")
    ImageDraw.Draw(img).ellipse((40, 40, 160, 160), fill="#7cc4ff")
    ImageDraw.Draw(img).rectangle((220, 80, 360, 120), fill="#e8eef8")
    logo = cut_out(img)
    assert logo.getpixel((5, 5))[3] == 0 and logo.getpixel((100, 100)) == (124, 196, 255, 255)
    assert logo.getpixel((290, 100))[3] > 240  # light grey on black unmixes to nearly opaque white
    entry = save_logo(logo, tmp_path, "logos/logo-1.png", wordmark=True)
    assert (entry.width, entry.height) == (353, 153) and (tmp_path / "logos" / "logo-1.png").is_file()
    assert logo_colors(logo)[0] == "#7cc4ff"


def test_header_shows_the_logo_and_the_name_only_when_the_logo_lacks_it(plan, built_site):
    site_dir, images = built_site
    save_logo(Image.new("RGBA", (300, 100), "#7cc4ff"), site_dir, "logos/logo-1.png", wordmark=True)
    logo = ManifestLogo(file="logos/logo-1.png", width=300, height=100, wordmark=True)
    html = render_site(plan, images, site_dir, logo=logo)
    # light blue reads on the dark palette but vanishes on its light version, so light mode shows it inverted
    assert html.count('<img class="brand__logo brand__logo--flip-light" src="logos/logo-1.png" alt="Lunar Parks Service"') == 2
    assert "brand__name" not in html and "brand__mark" not in html
    html = render_site(plan, images, site_dir, logo=logo.model_copy(update={"wordmark": False}))
    assert '<span class="brand__name" aria-hidden="true">Lunar Parks Service</span>' in html
    assert check_site(site_dir) == []


def test_every_site_gets_a_privacy_page_and_a_fixed_copyright_line(plan_data, plan, built_site, tmp_path):
    site_dir, images = built_site
    privacy = (site_dir / "privacy.html").read_text(encoding="utf-8")
    contact = next(s for s in plan.sections if s.type == "contact")
    assert "<h1>Privacy policy</h1>" in privacy and f'href="mailto:{contact.email}"' in privacy
    assert 'href="privacy.html">Privacy policy</a>' in (site_dir / "index.html").read_text(encoding="utf-8")
    assert plan.sections[-1].copyright in privacy
    assert check_site(site_dir) == []

    del next(s for s in plan_data["sections"] if s["type"] == "footer")["copyright"]
    other = plan.model_validate(plan_data)
    html = render_site(other, images, site_dir)
    assert f"© {date.today().year} Lunar Parks Service. All rights reserved." in html
    (site_dir / "privacy.html").unlink()
    (site_dir / "index.html").write_text(html.replace('href="privacy.html"', 'href="terms.html"'), encoding="utf-8")
    assert "missing file: terms.html" in check_site(site_dir)


def test_bundled_privacy_translations_keep_the_english_shape():
    english = bundled_privacy("en")
    for path in PRIVACY_DIR.glob("*.json"):
        assert privacy_problems(Privacy.model_validate_json(path.read_text(encoding="utf-8")), english) == [], path.stem
    assert bundled_privacy("pt-BR") == bundled_privacy("pt") and bundled_privacy("sw") is None
    lost = english.model_copy(update={"intro": ["This policy explains how we handle data."], "parts": english.parts[1:]})
    assert privacy_problems(lost, english) == ["keep all 10 parts, in order"]
    assert privacy_problems(lost.model_copy(update={"parts": english.parts}), english) == [
        "intro, paragraph 1: keep the placeholders {name} exactly as written"]


def test_privacy_page_follows_the_site_language(plan_data, plan, built_site):
    site_dir, images = built_site
    plan_data["site"]["language"] = "de-AT"
    render_site(plan.model_validate(plan_data), images, site_dir)
    privacy = (site_dir / "privacy.html").read_text(encoding="utf-8")
    today = date.today()
    assert f"Zuletzt aktualisiert: {today.day}. {bundled_privacy('de').months[today.month - 1]} {today.year}" in privacy
    assert "Lunar Parks Service ist für die" in privacy and "<h2>Kontakt</h2>" in privacy

    english = bundled_privacy("en")
    plan_data["site"]["language"] = "sw"
    plan_data["privacy"] = english.model_copy(update={"contact": "Wasiliana nasi"}).model_dump()
    render_site(plan.model_validate(plan_data), images, site_dir)
    assert "<h2>Wasiliana nasi</h2>" in (site_dir / "privacy.html").read_text(encoding="utf-8")


def test_the_layout_planner_cannot_write_the_copyright():
    footer = PlanDraft.model_json_schema()["$defs"]["FooterDraft"]
    assert "copyright" not in footer["properties"]


def test_picking_another_logo_rebuilds_the_run(plan, tmp_path):
    run_dir = tmp_path / "moon-20260101-000000"
    site_dir = run_dir / "site"
    images = complete_images(plan, [], site_dir)
    logos = [save_logo(Image.new("RGBA", (200 + 100 * i, 100), "#7cc4ff"), site_dir, f"logos/logo-{i + 1}.png", True) for i in range(2)]
    (run_dir / "plan.json").write_text(plan.model_dump_json(), encoding="utf-8")
    write_manifest(run_dir, images, None, logos[0], logos)
    render_site(plan, images, site_dir, logo=logos[0])

    restyle(run_dir, logo=1)
    assert 'src="logos/logo-2.png"' in (site_dir / "index.html").read_text(encoding="utf-8")
    assert read_manifest(run_dir).logo == logos[1] and read_manifest(run_dir).logos == logos
    with zipfile.ZipFile(zip_path(run_dir)) as zf:
        assert 'src="logos/logo-2.png"' in zf.read("index.html").decode() and "privacy.html" in zf.namelist()
