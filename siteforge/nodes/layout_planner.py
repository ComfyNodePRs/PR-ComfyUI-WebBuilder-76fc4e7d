# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

from comfy_api.latest import io
from pydantic import ValidationError

from ..llm.planning import plan_layout
from ..schemas import describe_errors
from ..schemas.plan import Plan
from ..schemas.prd import Prd
from . import LLM, Project, free_vram


class SiteForgeLayoutPlanner(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeLayoutPlanner",
            display_name="SiteForge Layout Planner",
            category="Geekatplay Studio/SiteForge",
            description="LLM call 2: all copy, section order and one prompt per image slot, from the PRD. Saves plan.json.",
            inputs=[
                LLM.Input("llm", tooltip="Settings from SiteForge Ollama Config."),
                Project.Input("project", tooltip="The project from PRD Writer."),
                io.String.Input("plan_json", multiline=True, optional=True, default="",
                                tooltip="Paste a plan.json here to use it instead of calling the LLM."),
            ],
            outputs=[Project.Output(display_name="project"), io.String.Output(display_name="plan_json")],
        )

    @classmethod
    def execute(cls, llm, project, plan_json="") -> io.NodeOutput:
        if plan_json.strip():
            try:
                plan = Plan.model_validate_json(plan_json)
            except ValidationError as e:
                raise ValueError(f"The pasted plan is not valid:\n{describe_errors(e)}") from None
        elif project["prd"] is None:
            raise ValueError("No PRD yet: connect this to a PRD Writer.")
        else:
            free_vram()
            plan = plan_layout(llm, project["brief"], Prd.model_validate(project["prd"]))
        text = plan.model_dump_json(indent=2)
        (Path(project["run_dir"]) / "plan.json").write_text(text, encoding="utf-8")
        return io.NodeOutput({**project, "plan": plan.model_dump(mode="json")}, text)
