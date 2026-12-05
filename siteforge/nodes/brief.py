# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json

import torch
from comfy_api.latest import io
from PIL import Image

from ..builder.export import brief_slug, new_run_dir
from ..builder.logo import cut_out, logo_colors, save_logo
from ..schemas.plan import BACKGROUNDS, CURSORS, IMAGE_EFFECTS, LANGUAGE, TEXT_EFFECTS
from ..schemas.prd import SITE_TYPES, STYLES
from . import Project, References, out_root
from .images import to_pil
from .references import save_references


class SiteForgeBrief(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeBrief",
            display_name="SiteForge Brief",
            category="Geekatplay Studio/SiteForge",
            description="Starts a site project and its run folder under output/siteforge/.",
            inputs=[
                io.String.Input("prompt", multiline=True, default="Build me a website about national parks on the Moon",
                                tooltip="What the site is about, in one or two sentences."),
                io.Combo.Input("site_type", options=["auto", *SITE_TYPES], default="auto",
                               tooltip="Kind of site; auto lets the planner decide from the prompt."),
                io.Combo.Input("style", options=["auto", *STYLES], default="auto",
                               tooltip="Visual template; auto lets the planner pick the best fit."),
                io.String.Input("language", default="en", tooltip="Language code for the site copy, such as en, de, ja or pt-BR."),
                io.Int.Input("image_count", default=10, min=6, max=16,
                             tooltip="How many images the planner may ask for; each one is a sampler run."),
                io.String.Input("company_name", optional=True, default="",
                                tooltip="The business name, used as written on the site and in the logos. Empty lets the planner invent one."),
                io.String.Input("colors", optional=True, default="",
                                tooltip="Colour wishes, such as 'soft pink and cream' or 'black and gold'. Empty: four palettes "
                                        "are drawn from the subject. Switch palettes later in Preview & Export."),
                io.Combo.Input("background_effect", options=["auto", *BACKGROUNDS], default="auto", optional=True,
                               tooltip="Animated page background; auto lets the planner match it to the subject."),
                io.Combo.Input("mouse_effect", options=["auto", *CURSORS], default="auto", optional=True,
                               tooltip="What follows the mouse pointer; auto lets the planner decide."),
                io.Combo.Input("image_effect", options=["auto", *IMAGE_EFFECTS], default="auto", optional=True,
                               tooltip="How pictures appear and move; auto lets the planner decide."),
                io.Combo.Input("text_effect", options=["auto", *TEXT_EFFECTS], default="auto", optional=True,
                               tooltip="How headlines appear; auto lets the planner decide. All effects can be switched later in Preview & Export."),
                io.Image.Input("logo", optional=True,
                               tooltip="Your own logo, ideally a PNG with transparency. The palette is built around its colours "
                                       "and no logos are generated. A wide logo is taken to spell out the name."),
                io.Mask.Input("logo_mask", optional=True,
                              tooltip="The MASK output of Load Image, so a PNG logo keeps its transparency. Without one, "
                                      "a plain background around the logo is cut away."),
                References.Input("references", optional=True,
                                 tooltip="Your pictures and videos from SiteForge References; the prompt names them @image1, @video1 ..."),
            ],
            outputs=[Project.Output(display_name="project")],
        )

    @classmethod
    def execute(cls, prompt, site_type, style, language, image_count, company_name="", colors="", background_effect="auto",
                mouse_effect="auto", image_effect="auto", text_effect="auto", logo=None, logo_mask=None, references=None) -> io.NodeOutput:
        if not LANGUAGE.fullmatch(language):
            raise ValueError(f"language must be a code such as en, de, ja or pt-BR, not {language!r}.")
        brief = {"prompt": prompt, "site_type": site_type, "style": style, "language": language, "image_count": image_count,
                 "company_name": company_name.strip(), "colors": colors.strip(), "logo_colors": [],
                 "effects": {"background": background_effect, "cursor": mouse_effect, "images": image_effect, "text": text_effect}}
        run_dir = new_run_dir(out_root(), brief_slug(company_name or prompt))
        brief["references"] = save_references(references or [], run_dir)
        entry = None
        if logo is not None:
            img = to_pil(logo[0])
            if img.mode != "RGBA":
                if logo_mask is not None and logo_mask.max() > 0:  # Load Image gives an all-zero mask for images without alpha
                    alpha = Image.fromarray(((1 - logo_mask[0]).clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy(), "L")
                    img.putalpha(alpha.resize(img.size))
                else:
                    img = cut_out(img)
            brief["logo_colors"] = logo_colors(img)
            saved = save_logo(img, run_dir / "site", "logos/logo.png", wordmark=False)
            entry = {**saved.model_dump(), "wordmark": saved.width >= 2.2 * saved.height}
        (run_dir / "brief.json").write_text(json.dumps(brief, indent=2, ensure_ascii=False), encoding="utf-8")
        return io.NodeOutput({"run_dir": str(run_dir), "brief": brief, "prd": None, "plan": None, "images": [], "video": None,
                              "logo": entry, "logos": []})
