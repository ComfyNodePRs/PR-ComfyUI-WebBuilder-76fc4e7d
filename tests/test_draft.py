# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from siteforge.schemas.draft import PlanDraft, repair_links, to_plan_body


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
    spec = {"prompt": "a kettle on a fire", "alt": "A kettle"}
    draft_data["sections"].insert(1, {"type": "chapters", "id": "the-making", "heading": "From leaf to cup",
                                      "items": [{"title": t, "text": "Then this.", "image": spec} for t in ("Picking", "Rolling", "Firing")]})
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=99)
    assert [body.slot(i.image).role for i in body.sections[1].items] == ["banner"] * 3
    body = to_plan_body(PlanDraft.model_validate(draft_data), budget=6)
    assert [i.title for i in body.sections[1].items] == ["Picking", "Rolling"]
