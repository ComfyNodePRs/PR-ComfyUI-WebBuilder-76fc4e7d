# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json

import pytest
from pydantic import ValidationError

from siteforge.builder.checks import check_site
from siteforge.builder.export import complete_images
from siteforge.builder.render import render_site
from siteforge.schemas.plan import LAYOUTS, TEMPLATES, Plan

# the class each layout puts on the page
MARK = {"about_split": "about--{}", "card_grid": "cards--{}", "feature_icons": "features--{}", "gallery_masonry": "gallery--{}",
        "testimonials": "testimonials--{}", "stats_band": "stats__grid--{}", "timeline": "timeline--{}", "story": "story--{}",
        "chapters": "chapters--{}", "catalogue": "catalogue--{}", "skills": "skills--{}", "signup": "signup--{}",
        "video_gallery": "clips--{}"}
TEA = [
    {"type": "menu", "id": "menu", "heading": "Tea and sweets", "groups": [
        {"title": "Matcha", "items": [{"name": "Usucha", "price": "1,200 yen", "description": "Thin whisked matcha", "tag": "Seasonal"},
                                      {"name": "Koicha", "price": "1,600 yen"}]},
        {"title": "Wagashi", "items": [{"name": "Sakura mochi", "price": "450 yen"}]}]},
    {"type": "steps", "id": "your-visit", "heading": "Your visit", "items": [{"title": "Book", "text": "Pick a ceremony."},
                                                                        {"title": "Arrive", "text": "Leave your shoes."}]},
    {"type": "team", "id": "hosts", "heading": "Your hosts", "items": [{"name": "Aiko Tanaka", "role": "Tea master"},
                                                                       {"name": "Ren Sato", "role": "Confectioner", "text": "Makes every sweet."}]},
]


def with_sections(plan_data, template, layout_of=lambda t: None):
    data = json.loads(json.dumps(plan_data))
    data["site"]["template"] = template
    slots = [i["id"] for i in data["images"]]
    story = [{"type": "story", "id": "our-story", "heading": "Thirty years of tea", "lede": "It began with one kettle.",
              "text": ["Grandmother opened the door in 1994.", "The garden came later."], "signature": "Aiko"},
             {"type": "chapters", "id": "the-making", "heading": "From leaf to cup",
              "items": [{"title": "Picking", "text": "By hand, at dawn.", "image": slots[0]}, {"title": "Grinding", "text": "On stone.", "image": slots[1]}]}]
    shop = [{"type": "catalogue", "id": "shop", "heading": "Take some home",
             "items": [{"title": "Sencha tin", "price": "1,800 yen", "tags": ["Tea"], "image": slots[0]},
                       {"title": "Kyusu", "text": "Tokoname clay.", "tags": ["Teaware", "gifts"], "image": slots[1]},
                       {"title": "Gift box", "price": "4,500 yen", "tags": [" Gifts", "tea"], "image": slots[0]}]}]
    people = [{"type": "skills", "id": "craft", "heading": "What we know",
               "groups": [{"title": "Tea", "items": ["Matcha", "Sencha"]}, {"title": "Languages", "items": ["Japanese", "English"]}],
               "credentials_heading": "Recognition", "credentials": [{"title": "Tea master licence", "issuer": "Urasenke", "year": "2009"},
                                                                     {"title": "Best tea house, Kyoto"}]},
              {"type": "signup", "id": "book", "heading": "Join a ceremony", "note": "Pay on the day.",
               "sessions": [{"title": "Morning ceremony", "date": "Sat 14 March, 10:00", "price": "3,000 yen", "spots": 8, "left": 5},
                            {"title": "Night ceremony", "date": "Sat 14 March, 19:00", "spots": 6, "left": 1},
                            {"title": "Spring special", "date": "Sun 22 March, 14:00", "place": "Garden", "spots": 10, "left": 0}]}]
    clips = [{"type": "video_gallery", "id": "videos", "heading": "In motion",
              "items": [{"video": "videos/video1.mp4", "poster": "videos/video1.webp", "width": 1280, "height": 720, "title": "Pouring"}]}]
    data["sections"][-1:-1] = TEA + story + shop + people + clips
    for s in data["sections"]:
        s["layout"] = layout_of(s["type"])
    return Plan.model_validate(data)


@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize("pick", [0, 1, 2, 3])
def test_every_layout_renders_in_every_template(plan_data, tmp_path, template, pick):
    plan = with_sections(plan_data, template, lambda t: LAYOUTS[t][pick % len(LAYOUTS[t])] if t in LAYOUTS else None)
    (tmp_path / "videos").mkdir()
    for name in ("video1.mp4", "video1.webp"):
        (tmp_path / "videos" / name).write_bytes(b"x")
    html = render_site(plan, complete_images(plan, [], tmp_path), tmp_path)
    for s in plan.sections:
        if s.type in MARK:
            assert ("data-slideshow" if s.layout == "slideshow" else MARK[s.type].format(s.layout)) in html, (s.type, s.layout)
    assert '<span class="menu__price">1,200 yen</span>' in html and '<span class="menu__tag">Seasonal</span>' in html
    assert '<span class="step__num" aria-hidden="true">02</span>' in html
    assert '<span class="member__portrait member__initials" aria-hidden="true">AT</span>' in html
    assert '<p class="story__lede" data-reveal>It began with one kettle.</p>' in html and '<p class="story__sign" data-reveal>Aiko</p>' in html
    assert '<span class="chapter__num" aria-hidden="true">02</span>' in html
    # one chip per category, whatever its case or spacing; each item lists the chips that show it
    assert [c.split(">")[1] for c in html.split('<button class="chip" type="button" data-filter=')[1:]] == ["All</button", "Tea</button", "Teaware</button", "gifts</button"]
    assert 'data-tags="0"' in html and 'data-tags="1 2"' in html and 'data-tags="2 0"' in html
    assert '<p class="catalogue__price">4,500 yen</p>' in html
    assert '<li class="chip chip--static">Sencha</li>' in html and '<span class="cred__issuer">Urasenke</span>' in html
    assert '<strong>5</strong> spots left' in html and "Last spot" in html and "Fully booked" in html
    assert '<option disabled>Spring special · Sun 22 March, 14:00</option>' in html and 'style="--taken:37.5%"' in html
    assert check_site(tmp_path) == []


def test_layouts_default_to_the_templates_own(plan_data):
    for template in TEMPLATES:
        plan = with_sections(plan_data, template)
        gallery = next(s for s in plan.sections if s.type == "gallery_masonry")
        assert plan.layout(gallery) == {"dark-cinematic": "slideshow", "warm-craft": "grid"}.get(template, "masonry")
        assert plan.layout(next(s for s in plan.sections if s.type == "menu")) is None
    with pytest.raises(ValidationError, match="'marquee' is not one of card_grid's layouts"):
        with_sections(plan_data, "sci-fi-glass", lambda t: "marquee" if t == "card_grid" else None)


def test_marquee_repeats_the_quotes_for_eyes_only(plan_data, tmp_path):
    plan = with_sections(plan_data, "sci-fi-glass", lambda t: "marquee" if t == "testimonials" else None)
    html = render_site(plan, complete_images(plan, [], tmp_path), tmp_path)
    quotes = next(s for s in plan.sections if s.type == "testimonials").items
    assert html.count(quotes[0].quote) == 2 and html.count('<li class="testimonial panel" aria-hidden="true">') == len(quotes)

