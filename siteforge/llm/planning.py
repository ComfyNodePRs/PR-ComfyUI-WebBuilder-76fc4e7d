# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""LLM calls 1 and 2: brief -> PRD -> layout plan."""
from pathlib import Path

from ..builder.export import without_slots
from ..builder.render import bundled_privacy
from ..schemas.draft import PlanDraft, TranslatedPlanDraft, repair_links, to_plan_body
from ..schemas.plan import LAYOUTS, Labels, Plan, PlanBody, Privacy, Site, VideoPlan, privacy_problems, section_problems
from ..schemas.prd import VIDEO_HOSTS, Prd, PrdReply, prd_problems
from .ollama_client import LLMConfig, chat_json

PROMPTS = Path(__file__).resolve().parent / "prompts"


def _brief_text(brief: dict) -> str:
    text = (f"Brief: {brief['prompt']}\nSite type: {brief['site_type']}\nStyle: {brief['style']}\n"
            f"Site language: {brief['language']}\nImage budget: at most {brief['image_count']} images")
    if brief["company_name"]:
        text += f"\nCompany name: {brief['company_name']}"
    if brief["colors"]:
        text += f"\nColour wishes: {brief['colors']}"
    if brief["logo_colors"]:
        text += f"\nLogo colours, most used first: {', '.join(brief['logo_colors'])}"
    return text


def write_prd(cfg: LLMConfig, brief: dict) -> Prd:
    system = (PROMPTS / "prd.md").read_text(encoding="utf-8")
    prd = chat_json(cfg, system, _brief_text(brief), PrdReply, prd_problems).to_prd()
    if brief["company_name"]:
        prd.site_name = brief["company_name"]  # as the user wrote it, even when the model "improves" it
    if brief["style"] != "auto":
        prd.template = brief["style"].replace(" ", "-")
    chosen = {k: v for k, v in brief["effects"].items() if v != "auto"}
    prd.theme.effects = prd.theme.effects.model_copy(update=chosen)
    return prd


def video_slot(body: PlanBody, place: str) -> str:
    """The image slot a video at `place` animates: the hero background, the about picture or the quote background."""
    s = next(s for s in body.sections if s.type == VIDEO_HOSTS[place])
    return s.images[0] if s.type == "hero_parallax" else s.image


def translate_privacy(cfg: LLMConfig, language: str) -> Privacy:
    """The English privacy policy in `language`, for languages without a bundled translation."""
    english = bundled_privacy("en")
    system = (PROMPTS / "privacy.md").read_text(encoding="utf-8")
    user = f"Language: {language}\n\n{english.model_dump_json(indent=2)}"
    return chat_json(cfg, system, user, Privacy, lambda reply: privacy_problems(reply, english))


def plan_layout(cfg: LLMConfig, brief: dict, prd: Prd) -> Plan:
    system = (PROMPTS / "layout.md").read_text(encoding="utf-8")
    ids = ", ".join(s.id for s in prd.sections)
    user = f"{_brief_text(brief)}\nSection ids (the only valid section link targets): {ids}\n\nProduct brief:\n{prd.model_dump_json(indent=2)}"
    english = brief["language"].split("-")[0] == "en"

    def problems(draft: PlanDraft) -> list[str]:
        types = [s.type for s in draft.sections]
        found = section_problems(types)
        if prd.video and VIDEO_HOSTS[prd.video.place] not in types:
            found.append(f"keep the site map's {VIDEO_HOSTS[prd.video.place]} section: the video plays there")
        if not english and draft.labels.model_dump() == Labels().model_dump():
            found.append(f"translate every value in labels into {brief['language']}")
        return found

    draft = chat_json(cfg, system, user, PlanDraft if english else TranslatedPlanDraft, problems, repair_links)
    body = to_plan_body(draft, brief["image_count"])
    # the site map's layouts; one that does not suit the section's type leaves the template's default
    layouts = {s.id: s.layout for s in prd.sections}
    for s in body.sections:
        if layouts.get(s.id) in LAYOUTS.get(s.type, ()):
            s.layout = layouts[s.id]
    site = Site(name=prd.site_name, tagline=prd.tagline, language=brief["language"], template=prd.template, theme=prd.theme)
    video = prd.video and VideoPlan(slot=video_slot(body, prd.video.place), motion=prd.video.motion)
    privacy = None if english or bundled_privacy(brief["language"]) else translate_privacy(cfg, brief["language"])
    plan = Plan(site=site, **dict(body, video=video), privacy=privacy)
    if prd.video and prd.video.place == "hero":
        # the hero video plays alone, so a foreground layer would only be drawn to cover it
        hero = next(s for s in plan.sections if s.type == "hero_parallax")
        plan = without_slots(plan, set(hero.images[1:]))
    return plan
