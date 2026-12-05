# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""prd.json: what the PRD Writer decides before any layout work: brand, palette, fonts, tone and the site map."""
import colorsys
from typing import Literal

from pydantic import Field

from .plan import LAYOUTS, SECTION_TYPES, TEMPLATES, Colors, Effects, Fonts, Model, Palette, Slug, Theme, section_problems

SITE_TYPES = ("tourism", "product", "portfolio", "restaurant", "agency", "event", "nonprofit")
STYLES = ("dark cinematic", "light editorial", "sci-fi glass", "soft organic", "bold studio", "warm craft", "minimal luxe")
LAYOUT_NAMES = ("standard", *dict.fromkeys(name for names in LAYOUTS.values() for name in names))


class PrdSection(Model):
    id: Slug
    type: Literal[SECTION_TYPES]
    purpose: str = Field(description="What this section must achieve for the visitor.")
    content: str = Field(description="The facts, offers, names and messages its copy must cover.")
    layout: Literal[LAYOUT_NAMES] = Field("standard", description="One of the layouts the guide lists for this section type; standard for types with one layout.")


# The section type whose picture each video place animates.
VIDEO_HOSTS = {"hero": "hero_parallax", "about": "about_split", "quote": "parallax_quote"}


class PrdVideo(Model):
    place: Literal["hero", "about", "quote"] = Field(description="hero: behind the headline; about: in the about section's picture frame; quote: behind the quote.")
    motion: str = Field(description="What moves in the shot, in one sentence, for an image-to-video model.")
    reference: str = Field("", description="The tag of the user's video to play here, such as @video1; empty to generate one.")


class Prd(Model):
    site_name: str
    tagline: str
    site_type: Literal[SITE_TYPES]
    audience: str
    tone: str = Field(description="Voice of the copy, in a few words.")
    template: Literal[TEMPLATES]
    theme: Theme
    image_style: str = Field(description="One shared style phrase appended to every image prompt, so all images match.")
    logo_symbols: list[str] = Field([], description="Three simple symbol ideas for the logo mark, each one flat shape drawn from the subject.")
    logo_reference: str = Field("", description="The tag of the user's picture to redraw as the logo (a sketch, draft or old logo), such as @image3; empty for none.")
    sections: list[PrdSection] = Field(min_length=3, description="The site map, top to bottom.")
    video: PrdVideo | None = Field(None, description="A video clip, only when the brief asks for one; otherwise null.")

    def markdown(self) -> str:
        c, f = self.theme.colors, self.theme.fonts
        lines = [f"# {self.site_name}", "", f"*{self.tagline}*", "",
                 f"- **Site type:** {self.site_type}", f"- **Audience:** {self.audience}", f"- **Tone:** {self.tone}",
                 f"- **Template:** {self.template}, motion {self.theme.motion}, radius {self.theme.radius}px",
                 f"- **Fonts:** {f.heading} (headings), {f.body} (body)",
                 *([f"- **Effects:** background {e.background}, mouse {e.cursor}, images {e.images}, text {e.text}"] if (e := self.theme.effects) else []),
                 f"- **Palette:** bg `{c.bg}`, surface `{c.surface}`, primary `{c.primary}`, accent `{c.accent}`, text `{c.text}`, muted `{c.muted}`",
                 *(f"- **Palette option:** {p.name} (bg `{p.colors.bg}`, primary `{p.colors.primary}`, accent `{p.colors.accent}`)" for p in self.theme.palettes),
                 f"- **Image style:** {self.image_style}"]
        if self.logo_symbols:
            lines.append(f"- **Logo symbols:** {'; '.join(self.logo_symbols)}")
        if self.logo_reference:
            lines.append(f"- **Logo prototype:** {self.logo_reference}")
        if self.video:
            lines.append(f"- **Video:** {self.video.place}, {self.video.reference or self.video.motion}")
        lines += ["", "## Site map", ""]
        for i, s in enumerate(self.sections, 1):
            shape = f", {s.layout}" if s.layout in LAYOUTS.get(s.type, ()) else ""
            lines += [f"{i}. **{s.id}** ({s.type}{shape}): {s.purpose}", f"   {s.content}"]
        return "\n".join(lines) + "\n"


class ThemeReply(Model):
    """The theme as the LLM writes it: four palettes and no `colors`; the first palette becomes `colors`."""
    palettes: list[Palette] = Field(min_length=4, max_length=4, description="Four palettes for this subject, your recommendation first.")
    fonts: Fonts
    radius: int = Field(16, ge=0, le=48)
    motion: Literal["low", "medium", "high"] = "high"
    effects: Effects


class PrdVideoReply(PrdVideo):
    reference: str = Field(description=PrdVideo.model_fields["reference"].description)


class PrdSectionReply(PrdSection):
    layout: Literal[LAYOUT_NAMES] = Field(description=PrdSection.model_fields["layout"].description)


class PrdReply(Prd):
    """What the PRD Writer's LLM must write: Ollama's schema-constrained output skips optional fields, so here the
    logo symbols, logo reference, palettes, effects, layouts and a video's reference are required (a pasted prd.json from before them
    still loads as a Prd)."""
    theme: ThemeReply
    video: PrdVideoReply | None = Field(None, description=Prd.model_fields["video"].description)
    sections: list[PrdSectionReply] = Field(min_length=3, description=Prd.model_fields["sections"].description)
    logo_symbols: list[str] = Field(min_length=3, max_length=3, description=Prd.model_fields["logo_symbols"].description)
    logo_reference: str = Field(description=Prd.model_fields["logo_reference"].description)

    def to_prd(self) -> Prd:
        data = self.model_dump()
        palettes = list(self.theme.palettes)
        if len({p.colors.dark for p in palettes}) < 2:  # all light or all dark: the last one offers the other mode
            palettes[-1] = Palette(name=palettes[-1].name, colors=palettes[-1].colors.flipped())
        data["theme"]["palettes"] = [p.model_dump() for p in distinct_pairs(palettes)]
        data["theme"]["colors"] = data["theme"]["palettes"][0]["colors"]
        if self.video and VIDEO_HOSTS[self.video.place] not in [s.type for s in self.sections]:
            data["video"]["place"] = "hero"  # a site map without the section it was meant for
        return Prd.model_validate(data)


def _close(a: str, b: str) -> bool:
    return sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (1, 3, 5)) < 40 ** 2


def _turn(color: str, degrees: int) -> str:
    h, light, s = colorsys.rgb_to_hls(*(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb((h + degrees / 360) % 1, light, max(s, .35)))


def _free(color: str, used: list[str], turns: tuple[int, ...]) -> str:
    """`color`, or the first turn of it that differs from every colour in `used` (the last turn when none does)."""
    tries = [_turn(color, d) if d else color for d in turns]
    return next((x for x in tries if not any(_close(x, u) for u in used)), tries[-1])


def distinct_pairs(palettes: list[Palette]) -> list[Palette]:
    """Local models repeat a pink across two palettes, or give an accent that is a shade of its primary. Such a primary
    or accent is turned round the colour wheel until it differs from every colour already used, so each palette
    offers its own pair instead of the run failing."""
    used, result = [], []
    for p in palettes:
        c = p.colors
        primary = _free(c.primary, used, (0, 40, -40, 80, -80, 120))
        used.append(primary)
        accent = _free(c.accent, used, (0, 150, -150, 110, -110, 180))
        used.append(accent)
        result.append(Palette(name=p.name, colors=Colors(**c.model_dump() | {"primary": primary, "accent": accent})))
    return result


def prd_problems(prd: PrdReply) -> list[str]:
    """Site map gaps (feedback for the model). Palettes are repaired in to_prd instead: a local model that repeats a
    colour keeps repeating it, and a weak palette must not fail the run."""
    return section_problems([s.type for s in prd.sections])
