# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""prd.json: what the PRD Writer decides before any layout work: brand, palette, fonts, tone and the site map."""
from typing import Literal

from pydantic import Field

from .plan import SECTION_TYPES, TEMPLATES, Fonts, Model, Palette, Slug, Theme, section_problems

SITE_TYPES = ("tourism", "product", "portfolio", "restaurant", "agency", "event", "nonprofit")
STYLES = ("dark cinematic", "light editorial", "sci-fi glass")


class PrdSection(Model):
    id: Slug
    type: Literal[SECTION_TYPES]
    purpose: str = Field(description="What this section must achieve for the visitor.")
    content: str = Field(description="The facts, offers, names and messages its copy must cover.")


class PrdVideo(Model):
    place: Literal["hero", "about", "quote"] = Field(description="hero: behind the headline; about: in the about section's picture frame; quote: behind the quote.")
    motion: str = Field(description="What moves in the shot, in one sentence, for an image-to-video model.")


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
    sections: list[PrdSection] = Field(min_length=8, description="The site map, top to bottom.")
    video: PrdVideo | None = Field(None, description="A video clip, only when the brief asks for one; otherwise null.")

    def markdown(self) -> str:
        c, f = self.theme.colors, self.theme.fonts
        lines = [f"# {self.site_name}", "", f"*{self.tagline}*", "",
                 f"- **Site type:** {self.site_type}", f"- **Audience:** {self.audience}", f"- **Tone:** {self.tone}",
                 f"- **Template:** {self.template}, motion {self.theme.motion}, radius {self.theme.radius}px",
                 f"- **Fonts:** {f.heading} (headings), {f.body} (body)",
                 f"- **Palette:** bg `{c.bg}`, surface `{c.surface}`, primary `{c.primary}`, accent `{c.accent}`, text `{c.text}`, muted `{c.muted}`",
                 *(f"- **Palette option:** {p.name} (bg `{p.colors.bg}`, primary `{p.colors.primary}`, accent `{p.colors.accent}`)" for p in self.theme.palettes),
                 f"- **Image style:** {self.image_style}"]
        if self.logo_symbols:
            lines.append(f"- **Logo symbols:** {'; '.join(self.logo_symbols)}")
        if self.video:
            lines.append(f"- **Video:** {self.video.place}, {self.video.motion}")
        lines += ["", "## Site map", ""]
        for i, s in enumerate(self.sections, 1):
            lines += [f"{i}. **{s.id}** ({s.type}): {s.purpose}", f"   {s.content}"]
        return "\n".join(lines) + "\n"


class ThemeReply(Model):
    """The theme as the LLM writes it: four palettes and no `colors`; the first palette becomes `colors`."""
    palettes: list[Palette] = Field(min_length=4, max_length=4, description="Four palettes for this subject, your recommendation first.")
    fonts: Fonts
    radius: int = Field(16, ge=0, le=48)
    motion: Literal["low", "medium", "high"] = "high"


class PrdReply(Prd):
    """What the PRD Writer's LLM must write: Ollama's schema-constrained output skips optional fields, so here the
    logo symbols and the palettes are required (a pasted prd.json from before them still loads as a Prd)."""
    theme: ThemeReply
    logo_symbols: list[str] = Field(min_length=3, max_length=3, description=Prd.model_fields["logo_symbols"].description)

    def to_prd(self) -> Prd:
        data = self.model_dump()
        data["theme"]["colors"] = data["theme"]["palettes"][0]["colors"]
        return Prd.model_validate(data)


def prd_problems(prd: PrdReply) -> list[str]:
    """Site map gaps, and palettes that do not offer a real choice (feedback for the model, not validation)."""
    found = section_problems([s.type for s in prd.sections])
    palettes = prd.theme.palettes
    if len({p.colors.dark for p in palettes}) < 2:
        found.append("the four palettes must include at least one light (near-white bg) and one dark (deep bg) palette")
    if len({p.colors.bg.lower() for p in palettes}) < len(palettes) or len({p.name.lower() for p in palettes}) < len(palettes):
        found.append("every palette needs its own name and its own bg colour")
    return found
