# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

from comfy_api.latest import io
from comfy_execution.graph_utils import ExecutionBlocker

from ..builder.logo import VARIANTS, cut_out, logo_prompts, save_logo
from ..schemas.prd import Prd
from . import Project
from .images import to_pil


def project_prd(project) -> Prd:
    if project["prd"] is None:
        raise ValueError("No PRD yet: connect this after a PRD Writer (paste a prd.json there to skip the LLM).")
    return Prd.model_validate(project["prd"])


class SiteForgeLogoPromptList(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeLogoPromptList",
            display_name="SiteForge Logo Prompt List",
            category="Geekatplay Studio/SiteForge",
            description="One Ideogram 4 JSON caption per logo design (side by side, stacked, lettering, badge, monogram, line art), "
                        "in the brand's name, palette and type, on the site's background colour. Stops the chain when the Brief has your own logo.",
            inputs=[
                Project.Input("project", tooltip="The project from the PRD Writer or any later node."),
                io.Int.Input("count", default=6, min=4, max=len(VARIANTS), tooltip="How many logos to draw; each one is a sampler run."),
            ],
            outputs=[
                io.String.Output("prompts", display_name="prompts", is_output_list=True,
                                 tooltip="JSON captions for Ideogram 4; other text-to-image models read them as plain text."),
                io.Int.Output("widths", display_name="widths", is_output_list=True),
                io.Int.Output("heights", display_name="heights", is_output_list=True),
            ],
        )

    @classmethod
    def execute(cls, project, count) -> io.NodeOutput:
        if project["logo"] is not None:
            return io.NodeOutput(*[ExecutionBlocker(None)] * 3)
        prd = project_prd(project)
        prompts = logo_prompts(prd.site_name, prd.logo_symbols, prd.theme.colors, prd.theme.fonts.heading, count)
        return io.NodeOutput(*map(list, zip(*prompts)))


class SiteForgeLogoCollector(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeLogoCollector",
            display_name="SiteForge Logo Collector",
            category="Geekatplay Studio/SiteForge",
            description="Cuts each generated logo out of its flat background into a transparent PNG. The site shows the first; "
                        "click another one above the preview in SiteForge Preview & Export to switch.",
            is_input_list=True,
            inputs=[
                Project.Input("project", tooltip="The project from the Image Collector (or any node before the Site Builder)."),
                io.Image.Input("images", lazy=True, tooltip="One image per logo prompt, in Logo Prompt List order."),
            ],
            outputs=[Project.Output(display_name="project")],
        )

    @classmethod
    def check_lazy_status(cls, project, images):
        return ["images"] if images[0] is None and project[0]["logo"] is None else []

    @classmethod
    def execute(cls, project, images) -> io.NodeOutput:
        project = project[0]
        if project["logo"] is not None:
            return io.NodeOutput(project)
        logos_dir = Path(project["run_dir"]) / "site" / "logos"
        for old in logos_dir.glob("logo-*.png"):
            old.unlink()
        logos = [save_logo(cut_out(to_pil(image[0])), logos_dir.parent, f"logos/logo-{i + 1}.png", wordmark=True).model_dump()
                 for i, image in enumerate(images)]
        return io.NodeOutput({**project, "logo": logos[0], "logos": logos})
