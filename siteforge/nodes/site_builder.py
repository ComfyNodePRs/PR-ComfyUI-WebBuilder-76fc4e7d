# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import logging
import shutil
from pathlib import Path

from comfy_api.latest import io
from PIL import Image
from pydantic import ValidationError

from ..builder.checks import check_site
from ..builder.export import complete_images, copy_videos, read_manifest, write_manifest
from ..builder.creative import check_creative
from ..builder.render import render_site
from ..llm.creative import write_creative
from ..llm.ollama_client import OllamaError
from ..schemas import describe_errors
from ..schemas.creative import Creative
from ..schemas.manifest import ManifestImage, ManifestLogo, ManifestVideo
from ..schemas.plan import Plan
from . import LLM, Project, free_vram


class SiteForgeSiteBuilder(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeSiteBuilder",
            display_name="SiteForge Site Builder",
            category="Geekatplay Studio/SiteForge",
            description="Renders the plan with its template into the run folder's site/. Slots without an image get a placeholder. "
                        "Creative mode lets the LLM redesign a few sections; if its code fails the checks the site is built in template mode.",
            inputs=[
                Project.Input("project", tooltip="The project from Brief or a planner."),
                io.String.Input("plan_json", multiline=True, optional=True, default="",
                                tooltip="Paste a plan.json here to build from it instead of the project's plan."),
                io.Combo.Input("mode", options=["template", "creative"], default="template", optional=True,
                               tooltip="template: the template alone, no LLM. creative: LLM call 3 writes custom markup and CSS for 2-3 sections."),
                LLM.Input("llm", optional=True, tooltip="Settings from SiteForge Ollama Config; needed for creative mode."),
                io.String.Input("creative_json", multiline=True, optional=True, default="",
                                tooltip="Paste a creative.json here to use it instead of calling the LLM in creative mode."),
            ],
            outputs=[Project.Output(display_name="project"), io.String.Output(display_name="html")],
        )

    @classmethod
    def execute(cls, project, plan_json="", mode="template", llm=None, creative_json="") -> io.NodeOutput:
        try:
            if plan_json.strip():
                plan = Plan.model_validate_json(plan_json)
            elif project["plan"] is not None:
                plan = Plan.model_validate(project["plan"])
            else:
                raise ValueError("No plan yet: paste a plan.json into plan_json, or connect a Layout Planner.")
        except ValidationError as e:
            raise ValueError(f"The plan is not valid:\n{describe_errors(e)}") from None

        run_dir = Path(project["run_dir"])
        site_dir = run_dir / "site"
        images = complete_images(plan, [ManifestImage.model_validate(m) for m in project["images"]], site_dir)
        video = ManifestVideo.model_validate(project["video"]) if project["video"] else None
        if video is None:
            shutil.rmtree(site_dir / "media", ignore_errors=True)
        copy_videos(plan, run_dir)
        if plan.video and plan.video.source:
            with Image.open(run_dir / plan.slot(plan.video.slot).source) as poster:
                video = ManifestVideo(slot_id=plan.video.slot, file=plan.video.source, width=poster.width, height=poster.height)
        logos = [ManifestLogo.model_validate(m) for m in project["logos"]]
        logo = ManifestLogo.model_validate(project["logo"]) if project["logo"] else None
        if (picked := read_manifest(run_dir).logo) in logos:
            logo = picked  # clicked in the Preview node, so a rebuild keeps it
        saved = run_dir / "plan.json"
        if saved.is_file() and (old := Plan.model_validate_json(saved.read_text(encoding="utf-8")).site.theme).palettes == plan.site.theme.palettes:
            plan.site.theme.colors, plan.site.theme.start, plan.site.theme.effects = old.colors, old.start, old.effects  # likewise a picked palette and start mode
        (run_dir / "plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
        write_manifest(run_dir, images, video, logo, logos)
        creative = cls._creative(plan, images, run_dir, llm, creative_json) if mode == "creative" else None
        if creative is None:
            (run_dir / "creative.json").unlink(missing_ok=True)
        html = render_site(plan, images, site_dir, video, creative, logo)
        for problem in check_site(site_dir):
            logging.warning("SiteForge check: %s", problem)
        return io.NodeOutput({**project, "plan": plan.model_dump(mode="json")}, html)

    @staticmethod
    def _creative(plan: Plan, images: list[ManifestImage], run_dir: Path, llm, creative_json: str) -> Creative | None:
        if creative_json.strip():
            try:
                creative = Creative.model_validate_json(creative_json)
            except ValidationError as e:
                raise ValueError(f"The pasted creative.json is not valid:\n{describe_errors(e)}") from None
            if problems := check_creative(creative, plan, images)[1]:
                raise ValueError("The pasted creative.json fails the checks:\n" + "\n".join(problems))
        elif llm is None:
            raise ValueError("Creative mode needs an llm: connect SiteForge Ollama Config, or paste a creative.json.")
        else:
            free_vram()
            try:
                creative = write_creative(llm, plan, images)
            except OllamaError as e:
                logging.warning("SiteForge: creative mode failed, building in template mode. %s", e)
                return None
        (run_dir / "creative.json").write_text(creative.model_dump_json(indent=2), encoding="utf-8")
        return creative
