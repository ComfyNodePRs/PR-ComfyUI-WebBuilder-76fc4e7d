# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""What the Layout Planner LLM writes: a plan body with every image described inline where a section uses it.
Local models get id cross-references wrong, so code assigns image ids and roles, trims to the image budget and
repairs link targets instead of sending the plan back."""
from typing import Annotated, Literal, Union, get_args

from pydantic import Field, create_model
from pydantic.json_schema import SkipJsonSchema

from .plan import (SIZES, TARGET, AboutSplit, Card, CardGrid, Catalogue, CatalogueItem, Chapter, Chapters, Contact, Credential,
                   CtaBand, Faq, FeatureIcons, Footer, GalleryMasonry, HeroParallax, Labels, Link, Member, Menu, Model,
                   ParallaxQuote, PlanBody, Pricing, Session, Signup, SkillGroup, Skills, StatsBand, Steps, Story, Team, Testimonial, Testimonials,
                   Timeline, VideoGallery)


class ImageSpec(Model):
    prompt: str = Field(description="Text-to-image prompt: subject, setting, composition, lighting, mood, camera. No text in the image.")
    alt: str = Field(min_length=1, description="One sentence for screen readers, in the site language.")
    negative: str = "text, watermark, logo"
    aspect: Literal[tuple(SIZES)] | None = Field(None, description="Leave out, except 2:3 for a portrait-format gallery image.")
    based_on: str = Field(description="The tag of the user's picture a new image is made from (\"based on @image1\"), keeping its person, "
                                      "product or place; empty for none. The prompt says what is new.")
    reference: str = Field(description="The tag of the user's picture to show here unchanged, exactly as the user took it, such as @image1; "
                                       "empty to generate the image (also when it is based on one).")


class Headed(Model):
    """Sections whose templates show a visible h2. Required here, so a schema-constrained model has to write one
    instead of leaving the page without an outline."""
    heading: str = Field(min_length=1)


class HeroDraft(HeroParallax):
    images: list[ImageSpec] = Field(min_length=1, max_length=2, description="Background first, then the foreground subject on a plain sky.")


class AboutDraft(Headed, AboutSplit):
    image: ImageSpec


class CardDraft(Card):
    image: ImageSpec


class CardGridDraft(Headed, CardGrid):
    items: list[CardDraft] = Field(min_length=1)


class QuoteDraft(ParallaxQuote):
    image: ImageSpec


class GalleryDraft(Headed, GalleryMasonry):
    images: list[ImageSpec] = []


class TestimonialDraft(Testimonial):
    image: ImageSpec | None = None


class TestimonialsDraft(Headed, Testimonials):
    items: list[TestimonialDraft] = Field(min_length=1)


class CtaDraft(Headed, CtaBand):
    image: ImageSpec | None = None


class FeatureIconsDraft(Headed, FeatureIcons):
    pass


class TimelineDraft(Headed, Timeline):
    pass


class PricingDraft(Headed, Pricing):
    pass


class FaqDraft(Headed, Faq):
    pass


class MenuDraft(Headed, Menu):
    pass


class StepsDraft(Headed, Steps):
    pass


class MemberDraft(Member):
    image: ImageSpec | None = None


class TeamDraft(Headed, Team):
    items: list[MemberDraft] = Field(min_length=1)


class StoryDraft(Headed, Story):
    lede: str = Field(min_length=1, description=Story.model_fields["lede"].description)
    text: list[str] = Field(min_length=3, description=Story.model_fields["text"].description)


class ChapterDraft(Chapter):
    image: ImageSpec


class ChaptersDraft(Headed, Chapters):
    items: list[ChapterDraft] = Field(min_length=2)


class CatalogueItemDraft(CatalogueItem):
    text: str = Field(description="One short line about the item: material, size, what it is for.")  # required: models skip optional fields
    image: ImageSpec


class CatalogueDraft(Headed, Catalogue):
    items: list[CatalogueItemDraft] = Field(min_length=6)


# Required in the drafts below: a schema-constrained model skips optional fields, and these are what it would skip.
class CredentialDraft(Credential):
    issuer: str = Field(description=Credential.model_fields["issuer"].description)
    year: str = Field(description=Credential.model_fields["year"].description)


class SkillGroupDraft(SkillGroup):
    items: list[str] = Field(min_length=3, description=SkillGroup.model_fields["items"].description)


class SkillsDraft(Headed, Skills):
    groups: list[SkillGroupDraft] = Field(min_length=1)
    credentials_heading: str = Field(description="Heading over the credentials, such as Awards and certifications; empty without credentials.")
    credentials: list[CredentialDraft] = Field(description="Awards, certifications, degrees, publications or notable clients the brief gives or the subject has; empty for none.")


class SessionDraft(Session):
    place: str = Field(description="Where it happens; empty when every session is at the same place.")
    price: str = Field(description="With the currency, such as £65; empty when it is free.")


class SignupDraft(Headed, Signup):
    sessions: list[SessionDraft] = Field(min_length=1)
    note: str = Field(description=Signup.model_fields["note"].description)


class ClipDraft(Model):
    video: str = Field(description="The tag of one of the user's videos, such as @video1.")
    title: str
    caption: str = ""


class VideoGalleryDraft(Headed, VideoGallery):
    items: list[ClipDraft] = Field(min_length=1)


class ContactDraft(Headed, Contact):
    pass


class FooterDraft(Footer):
    copyright: SkipJsonSchema[str] = ""  # the template writes it, so a model cannot get the year or the name wrong


DraftSection = Annotated[
    Union[HeroDraft, StatsBand, AboutDraft, CardGridDraft, FeatureIconsDraft, QuoteDraft, GalleryDraft,
          TimelineDraft, TestimonialsDraft, PricingDraft, MenuDraft, StepsDraft, TeamDraft, FaqDraft, StoryDraft,
          ChaptersDraft, CatalogueDraft, SkillsDraft, SignupDraft, VideoGalleryDraft, CtaDraft, ContactDraft, FooterDraft],
    Field(discriminator="type"),
]


class SeoDraft(Model):
    title: str
    description: str


class PlanDraft(Model):
    nav: list[Link] = []
    nav_cta: Link | None = None
    sections: list[DraftSection] = Field(min_length=1)
    seo: SeoDraft
    labels: Labels = Labels()


# For non-English sites every label is required, so the model has to write each one out instead of skipping the
# block and leaving the English defaults.
RequiredLabels = create_model("RequiredLabels", __base__=Model, **{name: (str, ...) for name in Labels.model_fields})


class TranslatedPlanDraft(PlanDraft):
    labels: RequiredLabels


DRAFTS = {get_args(c.model_fields["type"].annotation)[0]: c for c in get_args(get_args(DraftSection)[0])}


def site_map_draft(base: type[PlanDraft], types: list[str]) -> type[PlanDraft]:
    """`base` with exactly one section per site-map entry, each of its type, so the JSON grammar keeps the site map's
    types and order; abliterated models lose them otherwise (every section became a footer)."""
    return create_model(base.__name__, __base__=base, sections=(tuple[tuple(DRAFTS[t] for t in types)], ...))


def _is_link(obj) -> bool:
    return isinstance(obj, dict) and isinstance(obj.get("target"), str) and "label" in obj


def repair_links(data: dict) -> dict:
    """Point every link in a raw draft at something real: drop a leading #, map a section type to its id, drop dead
    links from lists, and send a dead single link (a button) to the contact section."""
    sections = [s for s in data.get("sections", []) if isinstance(s, dict)]
    ids = [s.get("id") for s in sections]
    by_type = {s.get("type"): s.get("id") for s in sections}
    fallback = by_type.get("contact") or by_type.get("cta_band") or (ids[0] if ids else "top")

    def resolve(link) -> bool:
        target = link["target"].strip().removeprefix("#")
        if target in ids or (":" in target and TARGET.fullmatch(target)):
            link["target"] = target
            return True
        if target in by_type:
            link["target"] = by_type[target]
            return True
        return False

    def walk(obj):
        items = obj.items() if isinstance(obj, dict) else enumerate(obj) if isinstance(obj, list) else ()
        for key, value in list(items):
            if isinstance(value, list) and value and all(_is_link(v) for v in value):
                obj[key] = [v for v in value if resolve(v)]
            elif _is_link(value):
                if not resolve(value):
                    value["target"] = fallback
            else:
                walk(value)

    walk(data)
    return data


def in_site(file: str) -> str:
    """Where the Site Builder copies a run's references/<name> video or poster: videos/<name>."""
    return "videos/" + file.removeprefix("references/")


def _clip(ref: dict, title: str, caption: str) -> dict:
    return {"video": in_site(ref["file"]), "poster": in_site(ref["poster"]), "width": ref["width"], "height": ref["height"],
            "title": title, "caption": caption}


def _removals(sections: list[dict]):
    """Image removals, cheapest loss first; each call drops one image. Lazy, so counts are read after earlier removals."""
    of = lambda t: [s for s in sections if s["type"] == t]  # noqa: E731
    for s in of("testimonials") + of("team"):
        for item in reversed(s["items"]):
            if item.get("image"):
                yield lambda item=item: item.update(image=None)
    for s in of("gallery_masonry"):
        for _ in range(len(s["images"]) - 3):
            yield s["images"].pop
    for s in of("catalogue"):
        for _ in range(len(s["items"]) - 6):
            yield s["items"].pop
    for s in of("card_grid"):
        for _ in range(len(s["items"]) - 3):
            yield s["items"].pop
    for s in of("chapters"):
        for _ in range(len(s["items"]) - 2):
            yield s["items"].pop
    for s in of("catalogue"):
        for _ in range(len(s["items"]) - 4):
            yield s["items"].pop
    for s in of("cta_band"):
        if s.get("image"):
            yield lambda s=s: s.update(image=None)
    for s in of("gallery_masonry"):
        for _ in range(len(s["images"])):
            yield s["images"].pop
    for s in of("hero_parallax"):
        for _ in range(len(s["images"]) - 1):
            yield s["images"].pop


def tag(text: str) -> str:
    """A reference tag as the Brief writes it, from what a model wrote: image1, @Image1 and @image1 are all @image1."""
    return "@" + text.strip().lstrip("@").lower()


def _specs(s: dict):
    """Every inline image of a raw draft section."""
    if s["type"] in ("hero_parallax", "gallery_masonry"):
        yield from s["images"]
    yield from (i["image"] for i in s.get("items", []) if isinstance(i, dict) and isinstance(i.get("image"), dict))
    if isinstance(s.get("image"), dict):
        yield s["image"]


def to_plan_body(draft: PlanDraft, budget: int, references: list[dict] = ()) -> PlanBody:
    """Give every inline image an id and a role, trim to `budget` generated images, show reference images as they are
    or make new images from them (those used nowhere join the gallery), turn video tags into clips (unplaced videos join the video gallery), and
    fill thin galleries with other images."""
    data = draft.model_dump(mode="json")
    sections = data["sections"]
    refs = {r["tag"]: r for r in references}

    def ref_of(spec: dict, key: str = "reference") -> dict | None:
        r = refs.get(tag(spec[key]))
        return r if r and r["kind"] == "image" else None

    removals = _removals(sections)
    while sum(1 for s in sections for spec in _specs(s) if not ref_of(spec)) > budget and (step := next(removals, None)):
        step()

    placed = {r["tag"] for s in sections for spec in _specs(s) for r in (ref_of(spec), ref_of(spec, "based_on")) if r}
    gallery = next((s for s in sections if s["type"] == "gallery_masonry"), None)
    if gallery is not None:
        gallery["images"] += [{"prompt": r["description"], "alt": r["description"] or r["tag"], "reference": r["tag"], "based_on": ""}
                              for r in references if r["kind"] == "image" and r["tag"] not in placed]

    clips = [s for s in sections if s["type"] == "video_gallery"]
    for s in clips:
        s["items"] = [_clip(refs[tag(c["video"])], c["title"], c["caption"]) for c in s["items"]
                      if refs.get(tag(c["video"]), {}).get("kind") == "video"]
    if clips:
        shown = {c["video"] for s in clips for c in s["items"]}
        clips[0]["items"] += [c for c in (_clip(r, "", "") for r in references if r["kind"] == "video") if c["video"] not in shown]

    slots = []

    def add(spec: dict, section: dict, role: str) -> str:
        slot_id = f"{section['id'][:40]}-{sum(1 for x in slots if x['section'] == section['id']) + 1}"
        spec, r, base = dict(spec), ref_of(spec), ref_of(spec, "based_on")
        del spec["reference"], spec["based_on"]
        if r:
            spec |= {"prompt": r["description"] or r["tag"], "source": r["file"]}
            if role == "gallery" and r["height"] > r["width"]:
                spec["aspect"] = "2:3"
        elif base:
            spec["based_on"] = base["file"]
        slots.append({"id": slot_id, "section": section["id"], "role": role, **spec})
        return slot_id

    for s in sections:
        if s["type"] == "hero_parallax":
            s["images"] = [add(spec, s, "parallax_background" if i == 0 else "parallax_foreground") for i, spec in enumerate(s["images"])]
        elif s["type"] == "gallery_masonry":
            s["images"] = [add(spec, s, "gallery") for spec in s["images"]]
        elif s["type"] in ("card_grid", "chapters", "catalogue", "testimonials", "team"):
            for item in s["items"]:
                if item.get("image"):
                    item["image"] = add(item["image"], s, {"card_grid": "card", "catalogue": "card", "chapters": "banner"}.get(s["type"], "portrait"))
        elif isinstance(s.get("image"), dict):
            s["image"] = add(s["image"], s, {"about_split": "card", "parallax_quote": "banner", "cta_band": "banner"}[s["type"]])

    others = [x["id"] for x in slots if x["role"] in ("card", "banner")] or [x["id"] for x in slots]
    for s in sections:
        if s["type"] == "gallery_masonry" and len(s["images"]) < 3:
            s["images"] += [i for i in others if i not in s["images"]][:3 - len(s["images"])]

    hero = next((x["id"] for x in slots if x["role"] == "parallax_background"), None)
    return PlanBody.model_validate({**data, "images": slots, "seo": {**data["seo"], "og_image": hero}})
