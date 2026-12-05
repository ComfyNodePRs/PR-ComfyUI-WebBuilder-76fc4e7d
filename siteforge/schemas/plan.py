# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""plan.json: the layout plan templates render from. Templates only ever read a validated Plan."""
import colorsys
import re
from typing import Annotated, Literal, Union, get_args

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, model_validator
from pydantic.json_schema import SkipJsonSchema

Slug = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]*$", max_length=48)]
Hex = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
TARGET = re.compile(r"[a-z][a-z0-9_-]*|https?://[^\s\"'<>]+|mailto:[^\s\"'<>]+|tel:[+0-9 ()\-]+")


def _check_target(value: str) -> str:
    if not TARGET.fullmatch(value):
        raise ValueError(f"{value!r} must be a section id from this plan, or a full https://, mailto: or tel: URL")
    return value


# A section id (a leading # is dropped), or an absolute http(s)/mailto/tel URL. Nothing else reaches an href.
Target = Annotated[str, BeforeValidator(lambda v: v.removeprefix("#") if isinstance(v, str) else v), AfterValidator(_check_target)]

YEARS = re.compile(r"\d{4}(\s*[-–]\s*(\d{2,4}|present|now))?", re.IGNORECASE)
LANGUAGE = re.compile(r"[a-z]{2,3}(-[A-Za-z]{2,4})?")
# The user's reference files: in the run folder as copied by the Brief, and the videos as copied into the site.
REFERENCE_FILE = r"^references/(image|video)\d{1,3}\.(png|jpe?g|webp)$"
SITE_VIDEO = r"^videos/video\d{1,3}\.mp4$"
TEMPLATES = ("sci-fi-glass", "dark-cinematic", "light-editorial", "soft-organic", "bold-studio", "warm-craft", "minimal-luxe")
ICONS = ("rocket", "shield", "map", "clock", "compass", "star", "camera", "globe", "users", "spark", "heart", "leaf")
# Open-licence (OFL) families that templates bundle as WOFF2, so a plan can never ask for a font the site lacks.
FONTS = ("Inter", "Space Grotesk", "Sora", "Manrope", "Outfit", "Plus Jakarta Sans", "Syne", "Playfair Display",
         "DM Serif Display", "Fraunces", "Cormorant Garamond", "JetBrains Mono")
# Page effects; every one of them stops under prefers-reduced-motion.
BACKGROUNDS = ("none", "stars", "petals", "leaves", "snow", "embers", "bubbles", "fireflies", "aurora", "waves")
CURSORS = ("none", "glow", "trail", "ring", "magnetic")
IMAGE_EFFECTS = ("rise", "wipe", "zoom", "tilt", "kenburns")
TEXT_EFFECTS = ("rise", "split", "blur", "scramble", "shimmer")
# Section layouts; the first is the default unless the template has its own (TEMPLATE_LAYOUTS). Other types have one.
LAYOUTS = {
    "about_split": ("split", "overlap", "wide"),
    "card_grid": ("grid", "rows", "carousel"),
    "feature_icons": ("grid", "list", "bento"),
    "gallery_masonry": ("masonry", "grid", "strip", "slideshow"),
    "testimonials": ("grid", "spotlight", "marquee"),
    "faq": ("accordion", "side"),
    "stats_band": ("band", "cards"),
    "timeline": ("vertical", "horizontal"),
    "story": ("side", "column"),
    "chapters": ("wide", "alternate"),
    "catalogue": ("grid", "rows"),
    "skills": ("groups", "split"),
    "signup": ("split", "stacked"),
    "video_gallery": ("grid", "feature"),
}
TEMPLATE_LAYOUTS = {
    "dark-cinematic": {"gallery_masonry": "slideshow"},
    "soft-organic": {"about_split": "overlap", "testimonials": "spotlight"},
    "bold-studio": {"feature_icons": "bento", "testimonials": "marquee"},
    "warm-craft": {"gallery_masonry": "grid"},
    "minimal-luxe": {"about_split": "wide", "feature_icons": "list", "testimonials": "spotlight", "faq": "side"},
}
# Image size per aspect; every side is a multiple of 16, which FLUX-class models need.
SIZES = {"21:9": (2048, 880), "16:9": (1536, 864), "4:3": (1024, 768), "3:2": (1216, 832), "2:3": (832, 1216), "1:1": (768, 768)}
ROLE_ASPECT = {"parallax_background": "21:9", "parallax_foreground": "21:9", "banner": "16:9", "card": "4:3", "gallery": "3:2", "portrait": "1:1"}


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two #rrggbb colours."""
    def lum(c):
        ch = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in ch)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, t: float) -> str:
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (1, 3, 5))


def readable(color: str, backgrounds: tuple[str, ...], toward: str, need: float = 4.5) -> str:
    """`color` mixed towards `toward` just enough to reach `need`:1 on every background."""
    for step in range(11):
        c = mix(color, toward, step / 10)
        if all(contrast(c, b) >= need for b in backgrounds):
            return c
    return toward


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Link(Model):
    label: str
    target: Target

    @property
    def href(self) -> str:
        return self.target if ":" in self.target else "#" + self.target

    @property
    def is_section(self) -> bool:
        return ":" not in self.target


class Colors(Model):
    bg: Hex
    surface: Hex
    primary: Hex
    accent: Hex
    text: Hex
    muted: Hex

    @model_validator(mode="after")
    def _fix_contrast(self):
        """Nudge foreground colours just far enough for WCAG AA (4.5:1 for text and muted copy, 3:1 for buttons and
        accents), so a palette that misses by a little still builds instead of failing the run."""
        self.text = readable(self.text, (self.bg, self.surface), max(("#000000", "#ffffff"), key=lambda x: contrast(x, self.bg)))
        self.muted = readable(self.muted, (self.bg,), self.text)
        self.primary = readable(self.primary, (self.bg,), self.text, 3)
        self.accent = readable(self.accent, (self.bg,), self.text, 3)
        return self

    @property
    def dark(self) -> bool:
        return contrast(self.bg, "#000000") < contrast(self.bg, "#ffffff")

    def flipped(self) -> "Colors":
        """The same palette in the other mode: hues kept, background and text lightness swapped; primary and accent are
        then mixed towards the new text colour as far as contrast needs."""
        to_dark = not self.dark
        # (lightness, saturation cap) for bg, surface, text, muted
        targets = ((.085, .45), (.135, .4), (.92, .25), (.7, .2)) if to_dark else ((.955, .5), (.99, .5), (.13, .4), (.38, .25))
        new = {}
        for key, source, (light, cap) in zip(("bg", "surface", "text", "muted"), ("bg", "bg", "text", "muted"), targets):
            # surface takes the background's hue: a white card would otherwise turn neutral grey
            h, _, s = colorsys.rgb_to_hls(*(int(getattr(self, source)[i:i + 2], 16) / 255 for i in (1, 3, 5)))
            new[key] = "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb(h, light, min(s, cap)))
        return Colors(**new, primary=self.primary, accent=self.accent)


class Fonts(Model):
    heading: Literal[FONTS]
    body: Literal[FONTS]


class Palette(Model):
    name: str = Field(description="Two or three evocative words, such as Hanami Dawn.")
    colors: Colors


class Effects(Model):
    background: Literal[BACKGROUNDS] = Field(description="Animated page background: falling petals, leaves or snow, rising embers or bubbles, "
                                                         "fireflies, twinkling stars, aurora light or waves; none for a still page.")
    cursor: Literal[CURSORS] = Field(description="Mouse effect: glow (soft light under the pointer), trail (a trail of the background's "
                                                 "particles or sparks), ring (a ring that follows), magnetic (buttons lean towards the pointer).")
    images: Literal[IMAGE_EFFECTS] = Field(description="How pictures appear: rise (fade up), wipe (open like a curtain), zoom (settle from a "
                                                       "close crop), tilt (lean in 3D towards the pointer), kenburns (slow continuous pan and zoom).")
    text: Literal[TEXT_EFFECTS] = Field(description="How headlines appear: rise, split (word by word), blur (out of focus into focus), "
                                                    "scramble (letters decode), shimmer (a light sweeps through the letters).")


# Each template's own effects, used by plans without `effects` (older plans keep the look they were built with).
TEMPLATE_EFFECTS = {
    "sci-fi-glass": Effects(background="stars", cursor="none", images="rise", text="rise"),
    "dark-cinematic": Effects(background="none", cursor="none", images="wipe", text="rise"),
    "light-editorial": Effects(background="none", cursor="none", images="rise", text="rise"),
    "soft-organic": Effects(background="none", cursor="glow", images="zoom", text="blur"),
    "bold-studio": Effects(background="none", cursor="magnetic", images="tilt", text="split"),
    "warm-craft": Effects(background="none", cursor="none", images="zoom", text="rise"),
    "minimal-luxe": Effects(background="none", cursor="ring", images="kenburns", text="split"),
}


class Theme(Model):
    colors: Colors  # the palette the site uses; every site also gets it in the other mode
    fonts: Fonts
    radius: int = Field(16, ge=0, le=48)
    motion: Literal["low", "medium", "high"] = "high"
    palettes: list[Palette] = []  # the palettes offered for this site, one of them `colors`
    start: Literal["system", "light", "dark"] = "system"  # the mode a first-time visitor sees
    effects: Effects | None = None  # None: the template's own, see Site.effects

    def modes(self) -> dict[str, Colors]:
        return {"dark" if self.colors.dark else "light": self.colors, "light" if self.colors.dark else "dark": self.colors.flipped()}


class Site(Model):
    name: str
    tagline: str = ""
    language: str = Field("en", pattern=f"^{LANGUAGE.pattern}$")
    template: Literal[TEMPLATES]
    theme: Theme

    @property
    def effects(self) -> Effects:
        return self.theme.effects or TEMPLATE_EFFECTS[self.template]


class SectionBase(Model):
    # First, so a schema-constrained LLM picks the section kind before writing fields that differ between kinds
    # (Ollama emits properties in schema order). Each section narrows it to a Literal.
    type: str
    id: Slug
    eyebrow: str = ""
    heading: str = ""
    intro: str = ""
    # set from the PRD's site map, never written by the Layout Planner; None is the template's default
    layout: SkipJsonSchema[str | None] = None

    @model_validator(mode="after")
    def _check_layout(self):
        if self.layout is not None and self.layout not in LAYOUTS.get(self.type, ()):
            raise ValueError(f"layout {self.layout!r} is not one of {self.type}'s layouts: {', '.join(LAYOUTS.get(self.type, ())) or 'none'}")
        return self


class HeroParallax(SectionBase):
    type: Literal["hero_parallax"]
    heading: str
    subheading: str = ""
    cta: Link
    cta_secondary: Link | None = None
    images: list[Slug] = Field(min_length=1, description="Slot ids, back to front: background first, then foreground layers.")


class StatItem(Model):
    value: float
    decimals: int = Field(0, ge=0, le=3)
    prefix: str = ""
    suffix: str = ""
    label: str


class StatsBand(SectionBase):
    type: Literal["stats_band"]
    items: list[StatItem] = Field(min_length=1)


class AboutSplit(SectionBase):
    type: Literal["about_split"]
    text: list[str] = Field(min_length=1, description="Paragraphs.")
    bullets: list[str] = []
    image: Slug
    image_side: Literal["left", "right"] = "right"


class Card(Model):
    title: str
    text: str
    image: Slug
    meta: str = ""


class CardGrid(SectionBase):
    type: Literal["card_grid"]
    items: list[Card] = Field(min_length=1)


class Feature(Model):
    icon: Literal[ICONS]
    title: str
    text: str


class FeatureIcons(SectionBase):
    type: Literal["feature_icons"]
    items: list[Feature] = Field(min_length=1)


class ParallaxQuote(SectionBase):
    type: Literal["parallax_quote"]
    quote: str
    attribution: str = ""
    image: Slug


class GalleryMasonry(SectionBase):
    type: Literal["gallery_masonry"]
    images: list[Slug] = Field(min_length=1)


class TimelineItem(Model):
    date: str
    title: str
    text: str


class Timeline(SectionBase):
    type: Literal["timeline"]
    items: list[TimelineItem] = Field(min_length=1)


class Testimonial(Model):
    quote: str
    name: str
    role: str = ""
    image: Slug | None = None


class Testimonials(SectionBase):
    type: Literal["testimonials"]
    items: list[Testimonial] = Field(min_length=1)


class Tier(Model):
    name: str
    price: str
    period: str = ""
    features: list[str] = []
    cta: Link
    featured: bool = False


class Pricing(SectionBase):
    type: Literal["pricing"]
    tiers: list[Tier] = Field(min_length=1)


class MenuItem(Model):
    name: str
    price: str = Field(description="As the guest reads it, with the currency, such as 1,200 yen or €14.")
    description: str = ""
    tag: str = Field("", description="A short label such as Seasonal or Vegan; empty for none.")


class MenuGroup(Model):
    title: str
    items: list[MenuItem] = Field(min_length=1)


class Menu(SectionBase):
    type: Literal["menu"]
    groups: list[MenuGroup] = Field(min_length=1)


class Step(Model):
    title: str
    text: str


class Steps(SectionBase):
    type: Literal["steps"]
    items: list[Step] = Field(min_length=2)


class Member(Model):
    name: str
    role: str
    text: str = ""
    image: Slug | None = None


class Team(SectionBase):
    type: Literal["team"]
    items: list[Member] = Field(min_length=1)


class FaqItem(Model):
    question: str
    answer: str


class Faq(SectionBase):
    type: Literal["faq"]
    items: list[FaqItem] = Field(min_length=1)


class Story(SectionBase):
    type: Literal["story"]
    lede: str = Field("", description="One or two sentences set large beside or above the story.")
    text: list[str] = Field(min_length=1, description="Paragraphs.")
    signature: str = ""


class Chapter(Model):
    title: str
    text: str
    image: Slug


class Chapters(SectionBase):
    type: Literal["chapters"]
    items: list[Chapter] = Field(min_length=1)


class Clip(Model):
    video: str = Field(pattern=SITE_VIDEO)
    poster: str = Field(pattern=r"^videos/video\d{1,3}\.webp$")
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    title: str
    caption: str = ""


class VideoGallery(SectionBase):
    type: Literal["video_gallery"]
    items: list[Clip] = Field(min_length=1)


class CatalogueItem(Model):
    title: str
    text: str = ""
    price: str = Field("", description="With the currency, such as €45 or from $120; empty when there is none.")
    tags: list[str] = Field(min_length=1, max_length=2, description="1 or 2 categories the visitor filters by, such as Rings or "
                                                                    "Earrings; the same 3 to 5 categories recur across the items.")
    image: Slug


class Catalogue(SectionBase):
    type: Literal["catalogue"]
    items: list[CatalogueItem] = Field(min_length=1)

    def filters(self) -> list[str]:
        """The items' tags as filter chips: each once (case ignored), in order of first use."""
        seen = {}
        for item in self.items:
            for t in item.tags:
                seen.setdefault(t.strip().casefold(), t.strip())
        return list(seen.values())

    def filters_of(self, item: CatalogueItem) -> list[int]:
        keys = [f.casefold() for f in self.filters()]
        return [keys.index(t.strip().casefold()) for t in item.tags]


class SkillGroup(Model):
    title: str = Field(description="What the chips are, such as Software, Specialties or Languages.")
    items: list[str] = Field(min_length=1, description="Short chips, one to three words each.")


class Credential(Model):
    title: str = Field(description="An award, certification, degree, publication, exhibition or notable client.")
    issuer: str = Field("", description="The organisation, event or publisher that gave it, never a year; empty when the title says it all.")
    year: str = Field("", description="Such as 2021 or 2018-2023; empty when unknown.")

    @model_validator(mode="after")
    def _year_in_issuer(self):
        # local models put the year in issuer as well, or only there
        if YEARS.fullmatch(self.issuer.strip()):
            self.year, self.issuer = self.year or self.issuer.strip(), ""
        return self


class Skills(SectionBase):
    type: Literal["skills"]
    groups: list[SkillGroup] = Field(min_length=1)
    credentials_heading: str = ""
    credentials: list[Credential] = []


class Session(Model):
    title: str
    date: str = Field(description="As visitors read it, with weekday and time, such as Sat 14 March, 10:00-13:00.")
    place: str = ""
    price: str = ""
    spots: int = Field(ge=1, le=10000, description="How many places the session has.")
    left: int = Field(ge=0, le=10000, description="How many are still free; 0 for a full session.")

    @model_validator(mode="after")
    def _fit(self):
        self.left = min(self.left, self.spots)  # never more free places than places
        return self


class Signup(SectionBase):
    type: Literal["signup"]
    sessions: list[Session] = Field(min_length=1)
    note: str = Field("", description="Small print under the form, such as how payment or cancelling works.")


class CtaBand(SectionBase):
    type: Literal["cta_band"]
    text: str = ""
    cta: Link
    image: Slug | None = None


class Contact(SectionBase):
    type: Literal["contact"]
    text: str = ""
    address: list[str] = []
    email: str = ""
    phone: str = ""
    hours: str = ""
    socials: list[Link] = []


class FooterColumn(Model):
    title: str
    links: list[Link]


class Footer(SectionBase):
    type: Literal["footer"]
    tagline: str = ""
    columns: list[FooterColumn] = []
    newsletter: str = Field("", description="Newsletter prompt; empty hides the field.")
    copyright: str = Field("", description="Empty shows the copyright symbol, the year, the site name and labels.rights.")


Section = Annotated[
    Union[HeroParallax, StatsBand, AboutSplit, CardGrid, FeatureIcons, ParallaxQuote, GalleryMasonry,
          Timeline, Testimonials, Pricing, Menu, Steps, Team, Faq, Story, Chapters, Catalogue, Skills, Signup, VideoGallery, CtaBand, Contact, Footer],
    Field(discriminator="type"),
]
SECTION_TYPES = tuple(get_args(c.model_fields["type"].annotation)[0] for c in get_args(get_args(Section)[0]))
# The page's h1 and its copyright line with the privacy link; the brief decides every other section.
REQUIRED_SECTIONS = ("hero_parallax", "footer")


def section_problems(types: list[str]) -> list[str]:
    """What a generated site map is missing from REQUIRED_SECTIONS, or gets wrong about their order."""
    problems = [f"add a {t} section" for t in REQUIRED_SECTIONS if t not in types]
    problems += [f"use only one {t} section" for t in ("hero_parallax", "footer", "contact") if types.count(t) > 1]
    if types and types[0] != "hero_parallax":
        problems.append("the first section must be hero_parallax")
    if types and types[-1] != "footer":
        problems.append("the last section must be footer")
    return problems


class ImageSlot(Model):
    id: Slug
    section: Slug
    role: Literal[tuple(ROLE_ASPECT)]
    aspect: Literal[tuple(SIZES)] | None = Field(None, description="Defaults by role; gallery may use 2:3 for portrait images.")
    width: int | None = Field(None, ge=64, le=4096, multiple_of=16, description="Defaults from aspect.")
    height: int | None = Field(None, ge=64, le=4096, multiple_of=16, description="Defaults from aspect.")
    prompt: str
    negative: str = ""
    alt: str = Field(min_length=1)
    source: str | None = Field(None, pattern=REFERENCE_FILE, description="A reference file of the run shown here instead of a generated image.")
    based_on: str | None = Field(None, pattern=REFERENCE_FILE, description="A reference picture of the run the generated image is made from, "
                                 "by an edit model that keeps its person, product or place.")

    @model_validator(mode="after")
    def _fill_size(self):
        self.aspect = self.aspect or ROLE_ASPECT[self.role]
        w, h = SIZES[self.aspect]
        self.width, self.height = self.width or w, self.height or h
        return self


class Labels(Model):
    """Fixed UI text in the templates; the planner translates it for non-English sites."""
    skip: str = "Skip to content"
    menu: str = "Menu"
    main_nav: str = "Main"
    next_section: str = "Scroll to the next section"
    highlights: str = "Highlights"
    quote: str = "Quote"
    image_viewer: str = "Image viewer"
    video_viewer: str = "Video player"
    play: str = "Play video"
    close: str = "Close"
    previous: str = "Previous image"
    next: str = "Next image"
    previous_item: str = "Previous"
    filter: str = "Filter"
    all: str = "All"
    spots_left: str = "spots left"
    last_spot: str = "Last spot"
    full: str = "Fully booked"
    session: str = "Session"
    reserve: str = "Reserve my spot"
    next_item: str = "Next"
    address: str = "Address"
    email: str = "Email"
    phone: str = "Phone"
    hours: str = "Hours"
    map: str = "Map placeholder"
    name: str = "Name"
    message: str = "Message"
    send: str = "Send message"
    form_sent: str = "Thanks! This demo form does not send messages yet."
    subscribe: str = "Subscribe"
    back_to_top: str = "Back to top"
    rights: str = "All rights reserved."
    privacy: str = "Privacy policy"
    back_home: str = "Back to the home page"
    dark_mode: str = "Dark mode"


class Seo(Model):
    title: str
    description: str
    og_image: Slug | None = None


class VideoPlan(Model):
    slot: Slug = Field(description="The image slot the clip animates; that image is its first frame and poster.")
    motion: str = Field(description="What moves in the clip, for the image-to-video prompt.")
    source: str | None = Field(None, pattern=SITE_VIDEO, description="The user's own video, played instead of generating one.")


PLACEHOLDER = re.compile(r"\{[a-z]+\}")


class PolicyPart(Model):
    heading: str
    text: list[str] = Field(min_length=1, description="Paragraphs in order; one that starts with '- ' is a list item.")


class Privacy(Model):
    """The privacy policy page in the site language. {name} stands for the site name; `updated` holds {month}, {day}
    and {year}. Bundled for common languages; the Layout Planner translates it for the others."""
    updated: str
    months: list[str] = Field(min_length=12, max_length=12)
    intro: list[str] = Field(min_length=1)
    parts: list[PolicyPart] = Field(min_length=1)
    contact: str


def privacy_problems(privacy: Privacy, english: Privacy) -> list[str]:
    """Where a translation lost the English text's shape: parts, paragraphs, list items or placeholders."""
    if len(privacy.parts) != len(english.parts):
        return [f"keep all {len(english.parts)} parts, in order"]
    pairs = [("intro", privacy.intro, english.intro)] + [(f"part {i + 1} ({e.heading})", p.text, e.text)
                                                         for i, (p, e) in enumerate(zip(privacy.parts, english.parts))]
    problems = [f"{where}: keep its {len(e)} paragraphs and list items, in order" for where, t, e in pairs if len(t) != len(e)]
    lines = [(f"{where}, paragraph {i + 1}", t, e) for where, ts, es in pairs if len(ts) == len(es) for i, (t, e) in enumerate(zip(ts, es))]
    for where, t, e in [("updated", privacy.updated, english.updated), *lines]:
        if sorted(PLACEHOLDER.findall(t)) != sorted(PLACEHOLDER.findall(e)):
            problems.append(f"{where}: keep the placeholders {' '.join(PLACEHOLDER.findall(e)) or '(none)'} exactly as written")
        if t.startswith("- ") != e.startswith("- "):
            problems.append(f"{where}: {'start with' if e.startswith('- ') else 'do not start with'} '- ' like the English")
    return problems


def walk(obj, name=""):
    """Yield (field name, value) for obj and everything nested in it; list items carry their list's field name."""
    yield name, obj
    if isinstance(obj, BaseModel):
        for field in type(obj).model_fields:
            yield from walk(getattr(obj, field), field)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value, name)


class PlanBody(Model):
    """Everything in a plan except `site`: what the Layout Planner writes, since name and theme come from the PRD."""
    nav: list[Link] = []
    nav_cta: Link | None = None
    sections: list[Section] = Field(min_length=1)
    images: list[ImageSlot] = []
    seo: Seo
    labels: Labels = Labels()
    video: VideoPlan | None = None

    @model_validator(mode="after")
    def _check_references(self):
        section_ids = [s.id for s in self.sections]
        slot_ids = [i.id for i in self.images]
        for kind, ids in (("section", section_ids), ("image", slot_ids)):
            dupes = sorted({i for i in ids if ids.count(i) > 1})
            if dupes:
                raise ValueError(f"duplicate {kind} ids: {', '.join(dupes)}")

        image_refs, links = set(), []
        for name, value in walk([self.nav, self.nav_cta, self.sections, self.seo]):
            if isinstance(value, Link):
                links.append(value)
            elif name in ("image", "images", "og_image") and isinstance(value, str):
                image_refs.add(value)

        if self.video:
            image_refs.add(self.video.slot)
        problems = []
        if missing := sorted(image_refs - set(slot_ids)):
            problems.append(f"images referenced but not defined in images[]: {', '.join(missing)} (defined: {', '.join(slot_ids) or 'none'})")
        if dead := sorted({l.target for l in links if l.is_section} - set(section_ids)):
            problems.append(f"links point to unknown sections: {', '.join(dead)} (section ids: {', '.join(section_ids)})")
        if orphans := sorted({i.section for i in self.images} - set(section_ids)):
            problems.append(f"image slots name unknown sections: {', '.join(orphans)} (section ids: {', '.join(section_ids)})")
        if problems:
            raise ValueError("; ".join(problems))
        return self

    def slot(self, slot_id: str) -> ImageSlot:
        return next(i for i in self.images if i.id == slot_id)


class Plan(PlanBody):
    site: Site
    privacy: Privacy | None = None  # None: the bundled text for the site language, else English

    def layout(self, section) -> str | None:
        """The section's layout: its own, else the template's, else the first; None for types with one layout."""
        options = LAYOUTS.get(section.type)
        return options and (section.layout or TEMPLATE_LAYOUTS.get(self.site.template, {}).get(section.type) or options[0])
