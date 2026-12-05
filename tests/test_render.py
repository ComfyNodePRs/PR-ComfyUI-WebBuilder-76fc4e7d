# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import pytest
from PIL import Image

from siteforge.builder.checks import check_site
from siteforge.builder.export import complete_images, copy_videos
from siteforge.builder.render import ink, render_site
from siteforge.llm.planning import video_slot
from siteforge.schemas.manifest import ManifestVideo
from siteforge.schemas.plan import TEMPLATES, Colors, Plan, contrast


def test_renders_every_section_and_image(plan, built_site):
    site_dir, images = built_site
    html = (site_dir / "index.html").read_text(encoding="utf-8")
    assert html.count("<h1") == 1
    for s in plan.sections:
        assert f'id="{s.id}"' in html
    for m in images:
        assert m.file in html
    css = (site_dir / "css" / "style.css").read_text(encoding="utf-8")
    assert f"--bg: {plan.site.theme.colors.bg};" in css
    assert (site_dir / "js" / "main.js").is_file()
    assert (site_dir / "favicon.svg").is_file()


def test_copy_is_html_escaped(plan_data, tmp_path):
    plan_data["sections"][0]["heading"] = "<script>alert(1)</script>"
    plan = Plan.model_validate(plan_data)
    images = complete_images(plan, [], tmp_path)
    html = render_site(plan, images, tmp_path)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_missing_image_file_is_a_clear_error(plan, built_site, tmp_path):
    _, images = built_site
    with pytest.raises(ValueError, match="no image file for slot"):
        render_site(plan, images[1:], tmp_path / "other")


@pytest.mark.parametrize("place, cls", [("hero", "hero__img"), ("about", "cover"), ("quote", "cover")])
@pytest.mark.parametrize("ext", ["mp4", "webp"])
def test_video_replaces_its_image_and_the_gallery_keeps_the_still(plan, built_site, place, cls, ext):
    site_dir, images = built_site
    slot = video_slot(plan, place)
    file = f"media/{slot}.{ext}"
    (site_dir / "media").mkdir()
    (site_dir / file).write_bytes(b"x")
    video = ManifestVideo(slot_id=slot, file=file, width=1344, height=576)
    next(s for s in plan.sections if s.type == "gallery_masonry").images.append(slot)  # small budgets reuse slots there
    html = render_site(plan, images, site_dir, video)
    assert html.count(f'src="{file}"') == 1
    still = next(m.file for m in images if m.slot_id == slot)
    section = html[html.index(f'id="{plan.slot(slot).section}"'):]
    if ext == "mp4":
        assert section.split("</section>")[0].count("<video") == 1 and html.count("<video") == 1
        assert f'<video class="{cls}" src="{file}" poster="{still}"' in html and "muted loop playsinline" in html
    else:
        assert f'<source srcset="{still}" media="(prefers-reduced-motion: reduce)"><img class="{cls}" src="{file}"' in section
    hero = next(s for s in plan.sections if s.type == "hero_parallax")
    # nothing is layered over a hero video
    assert html.count('class="hero__layer"') == (1 if place == "hero" else len(hero.images))
    assert check_site(site_dir) == []
    (site_dir / file).unlink()
    assert check_site(site_dir) == [f"missing file: {file}"]


@pytest.mark.parametrize("template", TEMPLATES)
def test_every_template_renders_with_only_the_assets_it_uses(plan_data, tmp_path, template):
    plan_data["site"]["template"] = template
    plan = Plan.model_validate(plan_data)
    html = render_site(plan, complete_images(plan, [], tmp_path), tmp_path)
    assert check_site(tmp_path) == []
    slideshow = template == "dark-cinematic"
    assert ("data-slideshow" in html) == ("vendor/swiper-bundle.min.js" in html) == slideshow
    vendor = {f.name for f in (tmp_path / "vendor").iterdir()}
    assert vendor == {"lenis.min.js", "lenis-LICENSE.txt"} | ({"swiper-bundle.min.js", "swiper-bundle.min.css", "swiper-LICENSE.txt"} if slideshow else set())
    fonts = {f.name for f in (tmp_path / "fonts").iterdir()}
    assert fonts == {f"{slug}-{part}" for slug in ("space-grotesk", "inter") for part in ("latin.woff2", "latin-ext.woff2", "LICENSE.txt")}


def test_ink_colours_are_readable_as_small_text():
    colors = Colors(bg="#f7f3ec", surface="#efe8dc", primary="#d08a2c", accent="#5fa88a", text="#1d1a17", muted="#5f5850")
    k = ink(colors)
    for c in (k["primary"], k["accent"]):
        assert min(contrast(c, colors.bg), contrast(c, colors.surface)) >= 4.5
    assert contrast(k["on_primary"], colors.primary) >= 4.5


def test_footer_skips_columns_whose_links_were_all_dropped(plan_data, tmp_path):
    footer = next(s for s in plan_data["sections"] if s["type"] == "footer")
    footer["columns"].append({"title": "Legal", "links": []})
    plan = Plan.model_validate(plan_data)
    html = render_site(plan, complete_images(plan, [], tmp_path), tmp_path)
    assert 'aria-label="Legal"' not in html and f'aria-label="{footer["columns"][0]["title"]}"' in html


def _references(run, names):
    (run / "references").mkdir(parents=True)
    for name in names:
        (run / "references" / f"{name}.mp4").write_bytes(b"clip")
        Image.new("RGB", (640, 360), "#335").save(run / "references" / f"{name}.webp")


def test_video_gallery_plays_the_users_clips(plan_data, tmp_path):
    plan_data["sections"].insert(-1, {"type": "video_gallery", "id": "videos", "heading": "In motion", "layout": "feature", "items": [
        {"video": "videos/video1.mp4", "poster": "videos/video1.webp", "width": 1280, "height": 720, "title": "Throwing"},
        {"video": "videos/video2.mp4", "poster": "videos/video2.webp", "width": 720, "height": 1280, "title": ""}]})
    plan = Plan.model_validate(plan_data)
    site = tmp_path / "site"
    _references(tmp_path, ("video1", "video2", "video3"))
    (site / "videos").mkdir(parents=True)
    (site / "videos" / "video3.mp4").write_bytes(b"from an earlier plan")
    copy_videos(plan, tmp_path)
    assert sorted(p.name for p in (site / "videos").iterdir()) == ["video1.mp4", "video1.webp", "video2.mp4", "video2.webp"]
    html = render_site(plan, complete_images(plan, [], site), site)
    assert '<ul class="clips clips--feature">' in html and 'data-video="videos/video2.mp4"' in html
    assert '<video class="player__video" src="videos/video1.mp4" controls playsinline preload="none"></video>' in html
    assert 'aria-label="Play video: Throwing"' in html and 'aria-label="Play video"' in html
    assert check_site(site) == []


def test_the_users_own_video_plays_in_the_hero(plan_data, tmp_path):
    slot = next(s for s in plan_data["sections"] if s["type"] == "hero_parallax")["images"][0]
    next(i for i in plan_data["images"] if i["id"] == slot)["source"] = "references/video1.webp"
    plan_data["video"] = {"slot": slot, "motion": "", "source": "videos/video1.mp4"}
    plan = Plan.model_validate(plan_data)
    site = tmp_path / "site"
    _references(tmp_path, ("video1",))
    copy_videos(plan, tmp_path)
    images = complete_images(plan, [], site)
    assert next(m for m in images if m.slot_id == slot).model == "reference"
    html = render_site(plan, images, site, ManifestVideo(slot_id=slot, file="videos/video1.mp4", width=640, height=360))
    assert f'<video class="hero__img" src="videos/video1.mp4" poster="images/{slot}.webp"' in html
    assert check_site(site) == []
