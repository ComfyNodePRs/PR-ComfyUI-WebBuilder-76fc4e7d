# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""prd.json: what the PRD Writer decides before any layout work: brand, palette, fonts, tone and the site map."""
from typing import Literal

from pydantic import Field

from .plan import SECTION_TYPES, TEMPLATES, Model, Slug, Theme, contrast, section_problems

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
                 f"- **Image style:** {self.image_style}"]
        if self.logo_symbols:
            lines.append(f"- **Logo symbols:** {'; '.join(self.logo_symbols)}")
        if self.video:
            lines.append(f"- **Video:** {self.video.place}, {self.video.motion}")
        lines += ["", "## Site map", ""]
        for i, s in enumerate(self.sections, 1):
            lines += [f"{i}. **{s.id}** ({s.type}): {s.purpose}", f"   {s.content}"]
        return "\n".join(lines) + "\n"


class PrdReply(Prd):
    """What the PRD Writer's LLM must write: Ollama's schema-constrained output skips optional fields, so here the
    logo symbols are required (a pasted prd.json from before logos still loads as a Prd)."""
    logo_symbols: list[str] = Field(min_length=3, max_length=3, description=Prd.model_fields["logo_symbols"].description)


def prd_problems(prd: Prd) -> list[str]:
    """Site map gaps, and a background the template's look cannot carry (feedback for the model, not validation)."""
    found = section_problems([s.type for s in prd.sections])
    bg = prd.theme.colors.bg
    if prd.template == "light-editorial" and contrast(bg, "#ffffff") > 1.25:
        found.append(f"light-editorial needs a near-white bg, {bg} is too dark; re-balance the whole palette for it")
    if prd.template != "light-editorial" and contrast(bg, "#000000") > 1.6:
        found.append(f"{prd.template} needs a deep, dark bg, {bg} is too light; re-balance the whole palette for it")
    return found
