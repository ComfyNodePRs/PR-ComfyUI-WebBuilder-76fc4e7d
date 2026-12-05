# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import pytest
from pydantic import ValidationError

from siteforge.schemas import describe_errors
from siteforge.schemas.plan import Credential, ImageSlot, Plan, Session, contrast, section_problems


def test_sample_plan_is_valid(plan):
    assert plan.sections[0].type == "hero_parallax"
    assert plan.sections[-1].type == "footer"
    assert len(plan.images) == 14


def test_unknown_image_reference_is_rejected(plan_data):
    plan_data["sections"][0]["images"].append("nope")
    with pytest.raises(ValidationError, match="not defined in images"):
        Plan.model_validate(plan_data)


def test_video_must_animate_a_defined_image(plan_data):
    plan_data["video"] = {"slot": "nope", "motion": "dust drifts"}
    with pytest.raises(ValidationError, match=r"images referenced but not defined in images\[\]: nope"):
        Plan.model_validate(plan_data)


def test_link_to_unknown_section_is_rejected(plan_data):
    plan_data["nav"].append({"label": "Ghost", "target": "ghost"})
    with pytest.raises(ValidationError, match="unknown sections: ghost"):
        Plan.model_validate(plan_data)


def test_duplicate_section_id_is_rejected(plan_data):
    plan_data["sections"][2]["id"] = "parks"
    with pytest.raises(ValidationError, match="duplicate section ids: parks"):
        Plan.model_validate(plan_data)


@pytest.mark.parametrize("target", ["javascript:alert(1)", "/privacy", "parks\" onclick=\"x"])
def test_unsafe_link_targets_are_rejected(plan_data, target):
    plan_data["nav"][0]["target"] = target
    with pytest.raises(ValidationError, match="must be a section id from this plan"):
        Plan.model_validate(plan_data)


def test_hash_prefixed_section_targets_are_accepted(plan_data):
    plan_data["nav"][0]["target"] = "#parks"
    assert Plan.model_validate(plan_data).nav[0].href == "#parks"


@pytest.mark.parametrize("field,value", [("colors", {"bg": "red;}body{display:none"}), ("fonts", {"heading": "X\";}"})])
def test_theme_values_cannot_inject_css(plan_data, field, value):
    plan_data["site"]["theme"][field].update(value)
    with pytest.raises(ValidationError):
        Plan.model_validate(plan_data)


def test_unknown_keys_are_rejected(plan_data):
    plan_data["sections"][0]["extra"] = 1
    with pytest.raises(ValidationError):
        Plan.model_validate(plan_data)


def test_errors_are_described_one_line_each(plan_data):
    plan_data["site"]["theme"]["colors"]["bg"] = "red"
    with pytest.raises(ValidationError) as e:
        Plan.model_validate(plan_data)
    assert describe_errors(e.value).startswith("site.theme.colors.bg: String should match pattern")
    with pytest.raises(ValidationError) as e:
        Plan.model_validate_json("{not json")
    assert describe_errors(e.value).startswith("(root): Invalid JSON")


def test_low_contrast_palettes_are_nudged_to_aa(plan_data):
    colors = plan_data["site"]["theme"]["colors"]
    colors.update(muted="#333844", accent="#2a1a10", text="#20242c")
    c = Plan.model_validate(plan_data).site.theme.colors
    assert contrast(c.text, c.bg) >= 4.5 and contrast(c.text, c.surface) >= 4.5
    assert contrast(c.muted, c.bg) >= 4.5 and contrast(c.accent, c.bg) >= 3
    assert c.primary == colors["primary"]
    assert round(contrast("#000000", "#ffffff"), 1) == 21.0


def test_image_size_follows_role_and_aspect():
    slot = ImageSlot(id="a", section="s", role="parallax_background", prompt="p", alt="x")
    assert (slot.aspect, slot.width, slot.height) == ("21:9", 2048, 880)
    tall = ImageSlot(id="b", section="s", role="gallery", aspect="2:3", prompt="p", alt="x")
    assert (tall.width, tall.height) == (832, 1216)
    with pytest.raises(ValidationError, match="multiple of 16"):
        ImageSlot(id="c", section="s", role="card", width=1000, height=768, prompt="p", alt="x")


def test_site_map_check():
    assert section_problems(["hero_parallax", "stats_band", "about_split", "card_grid", "parallax_quote", "gallery_masonry",
                             "testimonials", "faq", "cta_band", "contact", "footer"]) == []
    # only the hero and the footer are required; the brief decides the rest, so a story page needs no contact section
    assert section_problems(["hero_parallax", "story", "chapters", "gallery_masonry", "footer"]) == []
    assert section_problems(["about_split", "contact"]) == ["add a hero_parallax section", "add a footer section",
                                                           "the first section must be hero_parallax", "the last section must be footer"]
    assert section_problems(["hero_parallax", "contact", "contact", "footer"]) == ["use only one contact section"]


def test_a_session_never_has_more_free_places_than_places():
    assert Session(title="Class", date="Mon 9:00", spots=8, left=12).left == 8


def test_a_year_written_as_the_issuer_becomes_the_year():
    assert (Credential(title="Expo award", issuer="2020", year="2020").issuer, Credential(title="Lead artist", issuer="2021-2022").year) == ("", "2021-2022")
    assert Credential(title="Finalist", issuer="Art of 3D", year="2022").issuer == "Art of 3D"
