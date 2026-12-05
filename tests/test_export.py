# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import zipfile

from PIL import Image

from siteforge.builder.export import (brief_slug, complete_images, new_run_dir, save_animated_webp,
                                      save_slot_image, site_file, slot_prompt, slugify, without_slots, write_manifest,
                                      zip_path, zip_site)
from siteforge.schemas.manifest import Manifest, ManifestImage
from siteforge.schemas.plan import Plan


def test_placeholders_match_slot_sizes(plan, built_site):
    site_dir, images = built_site
    for slot, m in zip(plan.images, images):
        with Image.open(site_dir / m.file) as im:
            assert im.size == (slot.width, slot.height)
            assert (im.mode == "RGBA") == m.has_alpha == (slot.role == "parallax_foreground")


def test_manifest_round_trip(built_site, tmp_path):
    _, images = built_site
    write_manifest(tmp_path, images)
    manifest = Manifest.model_validate_json((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest.images == images


def test_zip_holds_the_site_at_its_root(built_site, tmp_path):
    site_dir, images = built_site
    zip_site(site_dir, tmp_path / "site.zip")
    names = set(zipfile.ZipFile(tmp_path / "site.zip").namelist())
    assert {"index.html", "css/style.css", "js/main.js", "favicon.svg"} <= names
    assert {m.file for m in images} <= names


def test_run_dir_and_slug(tmp_path):
    assert slugify("Lunar Parks Service!") == "lunar-parks-service"
    assert slugify("???") == "site"
    assert brief_slug("Build me a website about national parks on the Moon") == "national-parks-moon"
    assert brief_slug("Make a site") == "site"
    run_dir = new_run_dir(tmp_path, "lunar")
    assert run_dir.is_dir() and run_dir.name.startswith("lunar-")


def test_zip_is_named_after_the_slug(tmp_path):
    assert zip_path(tmp_path / "lunar-parks-20261202-221400") == tmp_path / "lunar-parks-20261202-221400" / "lunar-parks.zip"


def test_complete_images_keeps_real_images_and_prunes_stale_files(plan, tmp_path):
    site_dir = tmp_path / "site"
    (site_dir / "images").mkdir(parents=True)
    (site_dir / "images" / "old_slot.webp").write_bytes(b"x")
    (site_dir / "images" / "hero_bg.webp").write_bytes(b"real")
    real = ManifestImage(slot_id="hero_bg", file="images/hero_bg.webp", width=2048, height=880,
                         prompt="p", seed=7, model="flux", has_alpha=False)
    images = complete_images(plan, [real], site_dir)
    assert [m.slot_id for m in images] == [s.id for s in plan.images]
    assert images[0] == real and (site_dir / "images" / "hero_bg.webp").read_bytes() == b"real"
    assert all(m.model == "placeholder" for m in images[1:])
    assert not (site_dir / "images" / "old_slot.webp").exists()


def test_site_file_stays_inside_the_site_folder(tmp_path):
    run_id = "lunar-parks-20261202-221400"
    site_dir = tmp_path / run_id / "site"
    (site_dir / "css").mkdir(parents=True)
    (site_dir / "css" / "style.css").write_text("body{}")
    (tmp_path / run_id / "plan.json").write_text("{}")
    assert site_file(tmp_path, run_id, "css/style.css") == (site_dir / "css" / "style.css").resolve()
    for path in ("../plan.json", r"..\plan.json", "css/../../plan.json", str((tmp_path / run_id / "plan.json").resolve()), "missing.html", "css"):
        assert site_file(tmp_path, run_id, path) is None, path
    for bad_run in ("..", "../x-20261202-221400", "lunar-parks", "Lunar-20261202-221400"):
        assert site_file(tmp_path, bad_run, "css/style.css") is None, bad_run


def test_generated_images_are_fitted_to_the_slot(plan, tmp_path):
    slot = plan.slot("hero_bg")
    m = save_slot_image(Image.new("RGB", (1000, 1000), "red"), slot, tmp_path, "comfyui")
    with Image.open(tmp_path / m.file) as im:
        assert im.size == (slot.width, slot.height) and im.mode == "RGB"
    assert m.file == "images/hero_bg.webp" and m.model == "comfyui" and not m.has_alpha


def test_slot_prompt_adds_style_and_no_text_rule(plan):
    slot = plan.slot("hero_bg")
    prompt = slot_prompt(slot, "cinematic, teal and gold.")
    assert prompt.startswith(slot.prompt.rstrip(".")) and "cinematic, teal and gold." in prompt
    assert prompt.endswith("No text, letters, logos or watermarks.")
    assert slot_prompt(slot, "  ") == f"{slot.prompt.rstrip('.')}. No text, letters, logos or watermarks."


def test_without_slots_removes_the_hero_foreground_everywhere(plan):
    fg = next(s.id for s in plan.images if s.role == "parallax_foreground")
    trimmed = without_slots(plan, {fg})
    assert fg not in [s.id for s in trimmed.images]
    assert hero_section(trimmed).images == [hero_section(plan).images[0]]


def test_animated_webp_is_thinned_and_scaled(tmp_path):
    frames = [Image.new("RGB", (1344, 576), (i * 10, 0, 0)) for i in range(24)]
    size = save_animated_webp(frames, 24, tmp_path / "media" / "hero.webp")
    with Image.open(tmp_path / "media" / "hero.webp") as im:
        assert size == im.size == (960, 411) and im.n_frames == 12 and im.info["loop"] == 0


def hero_section(plan):
    return next(s for s in plan.sections if s.type == "hero_parallax")


def test_reference_pictures_are_turned_upright_and_fitted(plan_data, tmp_path):
    slot = next(i for i in plan_data["images"] if i["role"] == "card")
    slot["source"] = "references/image1.jpg"
    (tmp_path / "references").mkdir()
    photo = Image.new("RGB", (400, 200), "#ff0000")
    photo.paste((0, 0, 255), (200, 0, 400, 200))
    exif = photo.getexif()
    exif[0x0112] = 6  # a phone photo taken upright: shown turned 90 degrees clockwise
    photo.save(tmp_path / "references" / "image1.jpg", exif=exif)
    entry = next(m for m in complete_images(Plan.model_validate(plan_data), [], tmp_path / "site") if m.slot_id == slot["id"])
    with Image.open(tmp_path / "site" / entry.file) as im:
        assert entry.model == "reference" and im.size == (entry.width, entry.height)
        top, bottom = im.convert("RGB").getpixel((im.width // 2, 4)), im.convert("RGB").getpixel((im.width // 2, im.height - 4))
    assert top[0] > 200 > top[2] and bottom[2] > 200 > bottom[0]
