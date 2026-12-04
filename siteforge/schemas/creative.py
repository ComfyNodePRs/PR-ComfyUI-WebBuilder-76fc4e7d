# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""creative.json: what the Site Builder's creative mode (LLM call 3) writes on top of the template."""
from pydantic import Field

from .plan import Model, Plan, Slug

# Sections the LLM may redesign. Hero (h1, parallax, video), gallery (lightbox), contact (demo form) and footer keep
# their template markup because main.js and the page outline depend on it; the parallax quote keeps its veil because
# models put its text straight onto the photo, and legibility over an image cannot be checked.
REPLACEABLE = ("stats_band", "about_split", "card_grid", "feature_icons", "timeline", "testimonials", "pricing", "faq",
               "cta_band")



def redesignable(plan: Plan) -> list:
    """This plan's REPLACEABLE sections, except the one that shows the video: the markup allowlist has no <video>."""
    host = plan.video and plan.slot(plan.video.slot).section
    return [s for s in plan.sections if s.type in REPLACEABLE and s.id != host]


class CreativeSection(Model):
    section: Slug = Field(description="Id of the section this markup replaces.")
    html: str = Field(min_length=1, description="Everything inside the section element, no <section> tag itself.")


class Creative(Model):
    sections: list[CreativeSection] = Field(min_length=1, max_length=4)
    css: str = Field(description="Styles for the new markup; every selector starts with one of the redesigned section ids.")
