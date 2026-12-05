# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json
import threading
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from siteforge.llm import ollama_client
from siteforge.llm.ollama_client import LLMConfig, OllamaError, chat_json
from siteforge.llm.planning import plan_layout, write_prd
from siteforge.schemas.draft import PlanDraft, TranslatedPlanDraft
from siteforge.builder.render import bundled_privacy
from siteforge.schemas.plan import Labels, PlanBody, contrast
from siteforge.schemas.prd import Prd, PrdReply, PrdVideo, ThemeReply, _close, prd_problems

CFG = LLMConfig(url="http://ollama.test", model="m")
AUTO = {"background": "auto", "cursor": "auto", "images": "auto", "text": "auto"}


def fake_server(monkeypatch, replies):
    """Answer /api/chat with `replies` in turn and record every request body; /api/ps reports nothing loaded."""
    bodies = []

    def request(url, path, body=None, timeout=900):
        if path == "/api/ps":
            return {"models": []}
        bodies.append(body)
        return {"message": {"content": replies[len(bodies) - 1]}}

    monkeypatch.setattr(ollama_client, "_request", request)
    return bodies


@pytest.fixture
def prd(plan):
    sections = [{"id": s.id, "type": s.type, "purpose": "p", "content": "c"} for s in plan.sections]
    return Prd(site_name="Lunar Parks Service", tagline="t", site_type="tourism", audience="a", tone="t",
               template="sci-fi-glass", theme=plan.site.theme, image_style="cinematic", sections=sections,
               logo_symbols=["a crescent moon cradling a pine", "a ringed planet"])


def body_json(plan) -> str:
    return json.dumps(plan.model_dump(mode="json", exclude={"site", "privacy"}))


def test_every_call_unloads_and_sends_the_schema(monkeypatch, plan):
    bodies = fake_server(monkeypatch, [body_json(plan)])
    result = chat_json(CFG, "sys", "user", PlanBody)
    assert result.sections == plan.sections
    assert bodies[0]["keep_alive"] == 0 and bodies[0]["format"] == PlanBody.model_json_schema() and bodies[0]["stream"] is False


def test_invalid_reply_is_sent_back_with_its_errors(monkeypatch, plan):
    bodies = fake_server(monkeypatch, ["{not json", body_json(plan)])
    chat_json(CFG, "sys", "user", PlanBody)
    retry = bodies[1]["messages"]
    assert retry[-2] == {"role": "assistant", "content": "{not json"}
    assert "Invalid JSON" in retry[-1]["content"]


def test_gives_up_after_three_tries(monkeypatch):
    fake_server(monkeypatch, ["{}", "{}", "{}"])
    with pytest.raises(OllamaError, match="invalid JSON after 3 tries"):
        chat_json(CFG, "sys", "user", PlanBody)


def test_returns_only_after_the_model_left_vram(monkeypatch, plan):
    loaded = [[{"name": "m:latest"}], [{"name": "m:latest"}], []]
    polls = []

    def request(url, path, body=None, timeout=900):
        if path == "/api/ps":
            polls.append(path)
            return {"models": loaded[len(polls) - 1]}
        return {"message": {"content": body_json(plan)}}

    monkeypatch.setattr(ollama_client, "_request", request)
    monkeypatch.setattr(ollama_client.time, "sleep", lambda _: None)
    chat_json(CFG, "sys", "user", PlanBody)
    assert len(polls) == 3


def test_unreachable_server_has_a_clear_error():
    with pytest.raises(OllamaError, match="Ollama not reachable at http://127.0.0.1:9"):
        ollama_client.list_models("http://127.0.0.1:9", timeout=1)


def test_the_vision_list_has_only_models_that_take_pictures(monkeypatch):
    capabilities = {"qwen2.5vl:7b": ["completion", "vision"], "qwen3:30b": ["completion", "tools"]}

    def request(url, path, body=None, timeout=900):
        if path == "/api/tags":
            return {"models": [{"name": m} for m in ("qwen3:30b", "gpt-oss:20b", "qwen2.5vl:7b")]}
        if body["model"] not in capabilities:
            raise OllamaError("Ollama answered 500: read GGUF metadata")
        return {"capabilities": capabilities[body["model"]]}

    monkeypatch.setattr(ollama_client, "_request", request)
    assert ollama_client.vision_models(CFG.url) == ["qwen2.5vl:7b"]


@pytest.mark.parametrize("last", [{"status": "success"}, {"error": "pull model manifest: file does not exist"}])
def test_a_model_download_reports_progress_and_its_error(last):
    lines = [{"status": "pulling manifest"}, {"status": "pulling 1a2b", "total": 100, "completed": 40},
             {"status": "pulling 1a2b", "total": 100, "completed": 100}, last]
    requests = []

    class Ollama(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"".join(json.dumps(line).encode() + b"\n" for line in lines))

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Ollama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    progress = []
    fails = pytest.raises(OllamaError, match="could not download x/y:8b: pull model manifest") if "error" in last else nullcontext()
    try:
        with fails:
            ollama_client.pull(f"http://127.0.0.1:{server.server_port}", "x/y:8b", lambda *p: progress.append(p))
    finally:
        server.shutdown()
    assert requests == [("/api/pull", {"model": "x/y:8b"})]
    assert progress == [(40, 100), (100, 100)]


def test_planner_converts_the_draft_and_takes_the_site_from_the_prd(monkeypatch, draft_data, prd):
    brief = {"prompt": "moon parks", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10, "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    draft_data["nav_cta"]["target"] = "#nowhere"
    bodies = fake_server(monkeypatch, [json.dumps(draft_data)])
    result = plan_layout(CFG, brief, prd)
    assert len(bodies) == 1 and bodies[0]["format"] == PlanDraft.model_json_schema()
    assert result.site.theme == prd.theme and result.site.name == prd.site_name
    assert len(result.images) == 10 and result.nav_cta.target == "contact"


@pytest.mark.parametrize("place, host", [("hero", "hero_parallax"), ("about", "about_split"), ("quote", "parallax_quote")])
def test_planner_gives_a_requested_video_its_image(monkeypatch, draft_data, prd, place, host):
    brief = {"prompt": "moon parks with a video", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10, "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    fake_server(monkeypatch, [json.dumps(draft_data)])
    plain = plan_layout(CFG, brief, prd)
    assert plain.video is None
    prd.video = PrdVideo(place=place, motion="dust drifts")
    fake_server(monkeypatch, [json.dumps(draft_data)])
    result = plan_layout(CFG, brief, prd)
    section = next(s for s in result.sections if s.type == host)
    assert result.video.motion == "dust drifts" and result.slot(result.video.slot).section == section.id
    # a hero video plays alone, so its foreground layer is never drawn
    hero, plain_hero = (next(s for s in p.sections if s.type == "hero_parallax") for p in (result, plain))
    assert hero.images == (plain_hero.images[:1] if place == "hero" else plain_hero.images) and len(plain_hero.images) == 2
    assert {i.id for i in plain.images} - {i.id for i in result.images} == set(plain_hero.images[1:] if place == "hero" else [])
    assert "- **Video:** " + place + ", dust drifts" in prd.markdown()



def test_a_video_without_its_section_plays_in_the_hero(monkeypatch, draft_data, prd):
    data = json.loads(prd_reply(prd)) | {"video": {"place": "about", "motion": "dust drifts", "reference": ""}}
    data["sections"] = [s for s in data["sections"] if s["type"] != "about_split"]
    assert PrdReply.model_validate(data).to_prd().video.place == "hero"
    # the layout keeps the section the video plays in
    brief = {"prompt": "moon parks with a video", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10, "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    prd.video = PrdVideo(place="about", motion="dust drifts")
    dropped = {**draft_data, "sections": [s for s in draft_data["sections"] if s["type"] != "about_split"]}
    bodies = fake_server(monkeypatch, [json.dumps(dropped), json.dumps(draft_data)])
    assert plan_layout(CFG, brief, prd).video.motion == "dust drifts"
    assert "keep the site map's about_split section: the video plays there" in bodies[1]["messages"][-1]["content"]

VIDEO_REFS = [{"tag": f"@video{n}", "kind": "video", "file": f"references/video{n}.mp4", "poster": f"references/video{n}.webp",
               "width": 1280, "height": 720, "description": what} for n, what in ((1, "Hands shaping clay"), (2, "A kiln at night"))]


def test_user_videos_get_a_gallery_and_one_can_play_in_the_hero(monkeypatch, draft_data, prd):
    brief = {"prompt": "my pottery, @video2 behind the headline", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10,
             "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": VIDEO_REFS}
    reply = json.loads(prd_reply(prd)) | {"video": {"place": "about", "motion": "", "reference": "video2"}}
    bodies = fake_server(monkeypatch, [json.dumps(reply)])
    result = write_prd(CFG, brief)
    assert "- @video1 (video, 1280x720): Hands shaping clay" in bodies[0]["messages"][1]["content"]
    assert (result.video.reference, result.video.place) == ("@video2", "hero")
    assert [s.type for s in result.sections][-2:] == ["video_gallery", "footer"]
    fake_server(monkeypatch, [json.dumps(draft_data)])
    plan = plan_layout(CFG, brief, result)
    assert plan.video.source == "videos/video2.mp4" and plan.slot(plan.video.slot).source == "references/video2.webp"
    # without videos the site map has no video gallery
    reply["sections"].insert(1, {"id": "clips", "type": "video_gallery", "purpose": "p", "content": "c", "layout": "grid"})
    fake_server(monkeypatch, [json.dumps(reply)])
    result = write_prd(CFG, brief | {"references": []})
    assert "video_gallery" not in [s.type for s in result.sections] and result.video.reference == ""


def test_a_logo_prototype_becomes_the_logo_and_never_a_picture(monkeypatch, draft_data, prd):
    refs = [{"tag": "@image1", "kind": "image", "file": "references/image1.png", "width": 800, "height": 600, "description": "A pencil logo sketch"},
            {"tag": "@image2", "kind": "image", "file": "references/image2.jpg", "width": 600, "height": 900, "description": "A ranger"}]
    brief = {"prompt": "moon parks, @image1 is my logo sketch", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10,
             "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": refs}
    fake_server(monkeypatch, [json.dumps(json.loads(prd_reply(prd)) | {"logo_reference": "Image1"})])
    result = write_prd(CFG, brief)
    assert result.logo_reference == "@image1" and "- **Logo prototype:** @image1" in result.markdown()
    fake_server(monkeypatch, [json.dumps(draft_data)])
    sources = {i.source for i in plan_layout(CFG, brief, result).images}
    assert "references/image2.jpg" in sources and "references/image1.png" not in sources
    for wrong in ("@image9", "@video1", ""):
        fake_server(monkeypatch, [json.dumps(json.loads(prd_reply(prd)) | {"logo_reference": wrong})])
        assert write_prd(CFG, brief).logo_reference == ""


def test_planner_asks_for_translated_labels(monkeypatch, draft_data, prd):
    brief = {"prompt": "moon parks", "site_type": "auto", "style": "auto", "language": "de", "image_count": 16, "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    translated = {**draft_data, "labels": Labels(skip="Zum Inhalt").model_dump()}
    english = {**draft_data, "labels": Labels().model_dump()}
    bodies = fake_server(monkeypatch, [json.dumps(english), json.dumps(translated)])
    result = plan_layout(CFG, brief, prd)
    assert bodies[0]["format"] == TranslatedPlanDraft.model_json_schema()
    assert set(bodies[0]["format"]["$defs"]["RequiredLabels"]["required"]) == set(Labels.model_fields)
    assert "translate every value in labels into de" in bodies[1]["messages"][-1]["content"]
    assert result.labels.skip == "Zum Inhalt" and result.site.language == "de"


def test_draft_requires_headings_where_the_template_shows_one(monkeypatch, draft_data, prd):
    brief = {"prompt": "moon parks", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10, "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    headless = json.loads(json.dumps(draft_data))
    next(s for s in headless["sections"] if s["type"] == "faq")["heading"] = ""
    bodies = fake_server(monkeypatch, [json.dumps(headless), json.dumps(draft_data)])
    plan_layout(CFG, brief, prd)
    faq = PlanDraft.model_json_schema()["$defs"]["FaqDraft"]
    assert "heading" in faq["required"] and faq["properties"]["heading"]["minLength"] == 1
    assert "heading" in bodies[1]["messages"][-1]["content"]


PALETTES = [
    {"name": "Lunar Night", "colors": {"bg": "#05070d", "surface": "#0e1424", "primary": "#7cc4ff", "accent": "#ffcf6b", "text": "#e8eefc", "muted": "#8a96ab"}},
    {"name": "Earthlight", "colors": {"bg": "#f4f6fb", "surface": "#ffffff", "primary": "#2f5fa8", "accent": "#b5832a", "text": "#121826", "muted": "#566179"}},
    {"name": "Regolith", "colors": {"bg": "#16161a", "surface": "#222228", "primary": "#c9c9d1", "accent": "#ff8a5c", "text": "#f2f2f5", "muted": "#9a9aa6"}},
    {"name": "Solar Flare", "colors": {"bg": "#fff8ef", "surface": "#ffffff", "primary": "#c2410c", "accent": "#0f766e", "text": "#1c1410", "muted": "#6b5d52"}},
]


EFFECTS = {"background": "stars", "cursor": "glow", "images": "tilt", "text": "scramble"}


def prd_reply(prd: Prd, palettes=PALETTES, symbols=("a crescent moon", "a ringed planet", "a lunar rover")) -> str:
    """`prd` as the PRD Writer's LLM writes it: four palettes, effects and no theme.colors."""
    data = prd.model_dump(mode="json")
    data["theme"] = {k: v for k, v in data["theme"].items() if k in ThemeReply.model_fields} | {"palettes": palettes, "effects": EFFECTS}
    return json.dumps(data | {"logo_symbols": list(symbols)})


def test_palettes_always_offer_light_and_dark(prd):
    reply = PrdReply.model_validate_json(prd_reply(prd))
    assert prd_problems(reply) == [] and reply.to_prd().theme.palettes == reply.theme.palettes
    all_dark = [PALETTES[0], PALETTES[2], {**PALETTES[0], "name": "Lunar Dusk"}, {**PALETTES[2], "name": "Basalt"}]
    reply = PrdReply.model_validate_json(prd_reply(prd, all_dark))
    assert prd_problems(reply) == []  # repaired, never a reason to fail the run
    palettes = reply.to_prd().theme.palettes
    assert [p.colors.dark for p in palettes] == [True, True, True, False] and palettes[3].name == "Basalt"


def test_repeated_primaries_and_accents_are_turned_apart(prd):
    def recolor(palette, **change):
        return {**palette, "colors": palette["colors"] | change}
    # the cherry blossom run: one palette's accent a shade of its primary, two dark palettes with the same pink
    copied = [recolor(PALETTES[0], accent="#86c8ff"), PALETTES[1], recolor(PALETTES[2], primary="#7cc4ff"), PALETTES[3]]
    reply = PrdReply.model_validate_json(prd_reply(prd, copied))
    assert prd_problems(reply) == []  # a repair, not a reason to fail the run
    pairs = [c for p in reply.to_prd().theme.palettes for c in (p.colors.primary, p.colors.accent)]
    assert not any(_close(a, b) for i, a in enumerate(pairs) for b in pairs[i + 1:])
    theme = reply.to_prd().theme
    assert theme.palettes[0].colors.primary == "#7cc4ff" and theme.palettes[1] == reply.theme.palettes[1]
    assert theme.palettes[2].colors.primary != "#7cc4ff" and contrast(theme.palettes[2].colors.primary, theme.palettes[2].colors.bg) >= 3


def test_company_name_and_logo_colours_reach_the_prd(monkeypatch, prd):
    brief = {"prompt": "moon parks", "site_type": "auto", "style": "warm craft", "language": "en", "image_count": 10,
             "company_name": "Selene Trails", "colors": "silver and midnight blue", "logo_colors": ["#7cc4ff", "#05070d"],
             "effects": AUTO | {"background": "snow"}, "references": []}
    bodies = fake_server(monkeypatch, [prd_reply(prd, symbols=["a crescent moon"]), prd_reply(prd)])
    result = write_prd(CFG, brief)
    assert "logo_symbols" in bodies[0]["format"]["required"] and "logo_symbols" in bodies[1]["messages"][-1]["content"]
    assert {"palettes", "effects"} <= set(bodies[0]["format"]["$defs"]["ThemeReply"]["required"])
    assert type(result) is Prd
    assert ("Company name: Selene Trails\nColour wishes: silver and midnight blue\nLogo colours, most used first: #7cc4ff, #05070d"
            in bodies[0]["messages"][1]["content"])
    assert result.site_name == "Selene Trails" and "- **Logo symbols:** a crescent moon" in result.markdown()
    assert prd.template == "sci-fi-glass" and result.template == "warm-craft"  # the Brief's style wins
    assert [p.name for p in result.theme.palettes] == [p["name"] for p in PALETTES]
    assert result.theme.colors == result.theme.palettes[0].colors and "- **Palette option:** Earthlight" in result.markdown()
    # an effect picked in the Brief wins over the model's; "auto" keeps the model's
    assert result.theme.effects.model_dump() == EFFECTS | {"background": "snow"}
    assert "- **Effects:** background snow, mouse glow, images tilt, text scramble" in result.markdown()


def test_planner_translates_the_privacy_page_only_without_a_bundled_one(monkeypatch, draft_data, prd):
    brief = {"prompt": "moon parks", "site_type": "auto", "style": "auto", "language": "sw", "image_count": 10, "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    translated = {**draft_data, "labels": Labels(skip="Ruka hadi maudhui").model_dump()}
    english = bundled_privacy("en")
    swahili = english.model_copy(update={"contact": "Wasiliana nasi", "updated": "Imesasishwa: {day} {month} {year}"})
    unnamed = swahili.model_copy(update={"intro": ["Sera hii inaeleza jinsi tunavyoshughulikia data."]})
    bodies = fake_server(monkeypatch, [json.dumps(translated), unnamed.model_dump_json(), swahili.model_dump_json()])
    result = plan_layout(CFG, brief, prd)
    assert len(bodies) == 3 and bodies[1]["messages"][1]["content"].startswith("Language: sw\n")
    assert "keep the placeholders {name}" in bodies[2]["messages"][-1]["content"]
    assert result.privacy == swahili

    brief["language"] = "de"
    bodies = fake_server(monkeypatch, [json.dumps(translated)])
    assert plan_layout(CFG, brief, prd).privacy is None and len(bodies) == 1


def test_the_site_maps_layouts_reach_the_plan(monkeypatch, draft_data, prd):
    picks = {"card_grid": "carousel", "gallery_masonry": "marquee", "faq": "side"}  # marquee does not suit a gallery
    for s in prd.sections:
        s.layout = picks.get(s.type, "standard")
    assert "layout" in PrdReply.model_json_schema()["$defs"]["PrdSectionReply"]["required"]
    assert "(card_grid, carousel): " in prd.markdown() and "(gallery_masonry): " in prd.markdown()
    brief = {"prompt": "moon parks", "site_type": "auto", "style": "auto", "language": "en", "image_count": 10,
             "company_name": "", "colors": "", "logo_colors": [], "effects": AUTO, "references": []}
    fake_server(monkeypatch, [json.dumps(draft_data)])
    layouts = {s.type: s.layout for s in plan_layout(CFG, brief, prd).sections}
    assert layouts["card_grid"] == "carousel" and layouts["faq"] == "side" and layouts["gallery_masonry"] is None
