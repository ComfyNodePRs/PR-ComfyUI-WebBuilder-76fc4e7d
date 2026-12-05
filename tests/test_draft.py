# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import pytest
from pydantic import ValidationError

from siteforge.schemas.draft import PlanDraft, repair_links, site_map_draft, to_plan_body


def roles(body):
    return [s.role for s in body.images]


def test_inline_images_get_ids_roles_and_og_image(draft_data):
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=99)
    hero = body.sections[0]
    assert hero.images == ["hero-1", "hero-2"]
    assert roles(body)[:2] == ["parallax_background", "parallax_foreground"]
    assert body.seo.og_image == "hero-1"
    assert {"card", "banner", "gallery", "portrait"} <= set(roles(body))
    assert body.slot("hero-1").width == 2048


def test_budget_drops_portraits_first_then_extra_gallery_and_cards(draft_data):
    full = to_plan_body(PlanDraft.model_validate(draft_data), budget=99)
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=len(full.images) - 3)
    assert len(body.images) == len(full.images) - 3 and "portrait" not in roles(body)

    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=6)
    assert len(body.images) == 6
    assert sorted(roles(body)) == ["banner", "card", "card", "card", "card", "parallax_background"]
    gallery = next(s for s in body.sections if s.type == "gallery_masonry")
    assert len(gallery.images) == 3 and all(body.slot(i).role in ("card", "banner") for i in gallery.images)


def test_repair_links(draft_data):
    contact = next(s["id"] for s in draft_data["sections"] if s["type"] == "contact")
    footer = draft_data["sections"][-1]
    footer["columns"][0]["links"] += [{"label": "Privacy", "target": "/privacy"}, {"label": "FAQ", "target": "#faq"}]
    draft_data["nav_cta"] = {"label": "Join", "target": "newsletter"}
    draft_data["nav"].append({"label": "Gallery", "target": "gallery_masonry"})
    repaired = repair_links(draft_data)
    assert [l["target"] for l in footer["columns"][0]["links"]][-1] == "faq"
    assert "/privacy" not in str(repaired)
    assert repaired["nav_cta"]["target"] == contact
    assert repaired["nav"][-1]["target"] == "gallery"
    PlanDraft.model_validate(repaired)


def test_chapters_get_banner_images_and_keep_two_under_a_tight_budget(draft_data):
    spec = {"prompt": "a kettle on a fire", "alt": "A kettle", "reference": "", "based_on": ""}
    draft_data["sections"].insert(1, {"type": "chapters", "id": "the-making", "heading": "From leaf to cup",
                                      "items": [{"title": t, "text": "Then this.", "image": spec} for t in ("Picking", "Rolling", "Firing")]})
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=99)
    assert [body.slot(i.image).role for i in body.sections[1].items] == ["banner"] * 3
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=6)
    assert [i.title for i in body.sections[1].items] == ["Picking", "Rolling"]


def test_a_catalogue_shrinks_to_six_then_four_items_under_a_tight_budget(draft_data):
    spec = {"prompt": "a silver ring on linen", "alt": "A ring", "reference": "", "based_on": ""}
    draft_data["sections"].insert(1, {"type": "catalogue", "id": "shop", "heading": "The range", "items": [
        {"title": f"Piece {n}", "text": "Sterling silver.", "price": "€40", "tags": ["Rings"], "image": spec} for n in range(1, 10)]})
    draft = PlanDraft.model_validate(draft_data)
    body = to_plan_body(draft, budget=99)
    assert [body.slot(i.image).role for i in body.sections[1].items] == ["card"] * 9
    sizes = [len(to_plan_body(draft, budget=b).sections[1].items) for b in range(len(body.images), 0, -1)]
    # down to six early, then it waits for the other sections to give way before going down to four
    assert sizes[0] == 9 and sizes.count(6) > 1 and min(sizes) == 4


REFS = [{"tag": "@image1", "kind": "image", "file": "references/image1.jpg", "width": 600, "height": 900, "description": "A potter at her wheel"},
        {"tag": "@image2", "kind": "image", "file": "references/image2.png", "width": 600, "height": 800, "description": "A blue vase"},
        {"tag": "@video1", "kind": "video", "file": "references/video1.mp4", "poster": "references/video1.webp", "width": 1280,
         "height": 720, "description": "Hands shaping clay"},
        {"tag": "@video2", "kind": "video", "file": "references/video2.mp4", "poster": "references/video2.webp", "width": 720,
         "height": 1280, "description": "Glaze poured over a bowl"}]


def test_reference_pictures_are_shown_as_they_are_and_cost_no_budget(draft_data):
    about = next(s for s in draft_data["sections"] if s["type"] == "about_split")
    about["image"]["reference"] = "image1"  # as a model may write the tag
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=99, references=REFS)
    slot = body.slot(next(s for s in body.sections if s.type == "about_split").image)
    assert (slot.source, slot.prompt, slot.role) == ("references/image1.jpg", "A potter at her wheel", "card")
    # placed nowhere, so it joins the gallery, in portrait format like the picture
    extra = body.slot(next(s for s in body.sections if s.type == "gallery_masonry").images[-1])
    assert (extra.source, extra.aspect, extra.alt) == ("references/image2.png", "2:3", "A blue vase")
    tight = to_plan_body(PlanDraft.model_validate(draft_data), budget=6, references=REFS)
    assert sum(1 for i in tight.images if i.source is None) == 6
    assert {i.source for i in tight.images} >= {"references/image1.jpg", "references/image2.png"}


def test_images_made_from_a_reference_cost_budget_and_keep_it_out_of_the_gallery(draft_data):
    about = next(s for s in draft_data["sections"] if s["type"] == "about_split")
    about["image"] |= {"prompt": "the same woman as in the picture, now firing a kiln", "based_on": "@Image1"}
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=99, references=REFS)
    slot = body.slot(next(s for s in body.sections if s.type == "about_split").image)
    assert (slot.based_on, slot.source, slot.prompt) == ("references/image1.jpg", None, "the same woman as in the picture, now firing a kiln")
    gallery = [body.slot(i).source for i in next(s for s in body.sections if s.type == "gallery_masonry").images]
    assert "references/image1.jpg" not in gallery and "references/image2.png" in gallery
    tight = to_plan_body(PlanDraft.model_validate(draft_data), budget=6, references=REFS)
    assert sum(1 for i in tight.images if i.source is None) == 6
    # shown as it is wins over made from; a video or unknown tag is no picture to start from
    about["image"]["reference"] = "@image2"
    assert to_plan_body(PlanDraft.model_validate(draft_data), budget=99, references=REFS).slot(slot.id).based_on is None
    about["image"] |= {"reference": "", "based_on": "@video1"}
    assert to_plan_body(PlanDraft.model_validate(draft_data), budget=99, references=REFS).slot(slot.id).based_on is None


def test_video_tags_become_clips_and_every_video_is_shown(draft_data):
    draft_data["sections"].insert(-1, {"type": "video_gallery", "id": "videos", "heading": "In motion", "items": [
        {"video": "@video2", "title": "Glazing", "caption": "Blue on white"}, {"video": "@video9", "title": "Not a video"}]})
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=99, references=REFS)
    clips = next(s for s in body.sections if s.type == "video_gallery").items
    assert [(c.video, c.poster, c.width, c.title, c.caption) for c in clips] == [
        ("videos/video2.mp4", "videos/video2.webp", 720, "Glazing", "Blue on white"), ("videos/video1.mp4", "videos/video1.webp", 1280, "", "")]


def test_site_map_draft_holds_the_site_maps_types_and_order(draft_data):
    types = [s["type"] for s in draft_data["sections"]]
    schema = site_map_draft(PlanDraft, types)
    assert [s.type for s in schema.model_validate(draft_data).sections] == types
    sections = schema.model_json_schema()["properties"]["sections"]
    assert len(sections["prefixItems"]) == sections["minItems"] == sections["maxItems"] == len(types)
    with pytest.raises(ValidationError):  # all footers, as an abliterated model wrote them
        schema.model_validate({**draft_data, "sections": [draft_data["sections"][-1]] * len(types)})
