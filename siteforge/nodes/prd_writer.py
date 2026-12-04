# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

from comfy_api.latest import io
from pydantic import ValidationError

from ..llm.planning import write_prd
from ..schemas import describe_errors
from ..schemas.prd import Prd
from . import LLM, Project, free_vram


class SiteForgePrdWriter(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgePrdWriter",
            display_name="SiteForge PRD Writer",
            category="Geekatplay Studio/SiteForge",
            description="LLM call 1: brand, palette, fonts, tone and site map from the brief. Saves prd.json and prd.md.",
            inputs=[
                LLM.Input("llm", tooltip="Settings from SiteForge Ollama Config."),
                Project.Input("project", tooltip="The project from Brief."),
                io.String.Input("prd_json", multiline=True, optional=True, default="",
                                tooltip="Paste a prd.json here to use it instead of calling the LLM."),
            ],
            outputs=[Project.Output(display_name="project"), io.String.Output(display_name="prd_markdown")],
        )

    @classmethod
    def execute(cls, llm, project, prd_json="") -> io.NodeOutput:
        if prd_json.strip():
            try:
                prd = Prd.model_validate_json(prd_json)
            except ValidationError as e:
                raise ValueError(f"The pasted PRD is not valid:\n{describe_errors(e)}") from None
        else:
            free_vram()
            prd = write_prd(llm, project["brief"])
        run_dir = Path(project["run_dir"])
        (run_dir / "prd.json").write_text(prd.model_dump_json(indent=2), encoding="utf-8")
        (run_dir / "prd.md").write_text(prd.markdown(), encoding="utf-8")
        return io.NodeOutput({**project, "prd": prd.model_dump(mode="json")}, prd.markdown())
