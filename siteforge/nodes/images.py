# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

import torch
from comfy_api.latest import io
from PIL import Image

from ..builder.export import save_reference_image, save_slot_image, slot_prompt, without_slots
from ..schemas.plan import Plan
from . import Project


def project_plan(project) -> Plan:
    if project["plan"] is None:
        raise ValueError("No plan yet: connect this after a Layout Planner (paste a plan.json there to skip the LLM).")
    return Plan.model_validate(project["plan"])


def to_pil(image: torch.Tensor) -> Image.Image:
    """One [H, W, C] image in 0..1 as an RGB or RGBA PIL image."""
    return Image.fromarray((image.clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy())


class SiteForgeImagePromptList(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeImagePromptList",
            display_name="SiteForge Image Prompt List",
            category="Geekatplay Studio/SiteForge",
            description="One list item per image slot in the plan, so the text-to-image chain after it runs once per image. "
                        "Slots that show one of your reference pictures are left out.",
            inputs=[
                Project.Input("project", tooltip="The project from the Layout Planner."),
                io.String.Input("style_suffix", multiline=True, default="",
                                tooltip="Added to every prompt after the PRD's image style, to keep all images in one look."),
            ],
            outputs=[
                io.String.Output("prompts", display_name="prompts", is_output_list=True),
                io.String.Output("negatives", display_name="negatives", is_output_list=True,
                                 tooltip="Negative prompts, for models that use CFG."),
                io.Int.Output("widths", display_name="widths", is_output_list=True),
                io.Int.Output("heights", display_name="heights", is_output_list=True),
                io.String.Output("slot_ids", display_name="slot_ids", is_output_list=True,
                                 tooltip="Connect to the Image Collector so each image lands in its slot."),
            ],
        )

    @classmethod
    def execute(cls, project, style_suffix) -> io.NodeOutput:
        plan = project_plan(project)
        style = " ".join(s.strip() for s in ((project["prd"] or {}).get("image_style", ""), style_suffix) if s.strip())
        slots = [s for s in plan.images if s.source is None]
        return io.NodeOutput([slot_prompt(s, style) for s in slots], [s.negative for s in slots],
                             [s.width for s in slots], [s.height for s in slots], [s.id for s in slots])


class SiteForgeImageCollector(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeImageCollector",
            display_name="SiteForge Image Collector",
            category="Geekatplay Studio/SiteForge",
            description="Saves each generated image as WebP at its slot's size and records it in the project.",
            is_input_list=True,
            inputs=[
                Project.Input("project", tooltip="The project from the Layout Planner."),
                io.Image.Input("images", tooltip="One image per slot, in Image Prompt List order."),
                io.String.Input("slot_ids", force_input=True, tooltip="slot_ids from the Image Prompt List."),
                io.BackgroundRemoval.Input("bg_removal_model", optional=True,
                                           tooltip="Cuts the hero foreground out for depth parallax. Without it the hero keeps its background only."),
            ],
            outputs=[Project.Output(display_name="project")],
        )

    @classmethod
    def execute(cls, project, images, slot_ids, bg_removal_model=None) -> io.NodeOutput:
        project = project[0]
        bg_model = bg_removal_model[0] if bg_removal_model else None
        if len(images) != len(slot_ids):
            raise ValueError(f"Got {len(images)} images for {len(slot_ids)} slots: connect images and slot_ids through "
                             "the same Image Prompt List, with batch size 1.")
        plan = project_plan(project)
        site_dir = Path(project["run_dir"]) / "site"
        entries, dropped = [], set()
        for image, slot_id in zip(images, slot_ids):
            slot = plan.slot(slot_id)
            if slot.role == "parallax_foreground":
                if bg_model is None:
                    dropped.add(slot_id)
                    continue
                image = torch.cat((image, bg_model.encode_image(image).unsqueeze(-1).to(image)), dim=-1)
            entries.append(save_slot_image(to_pil(image[0]), slot, site_dir, "comfyui").model_dump())
        entries += [save_reference_image(slot, site_dir).model_dump() for slot in plan.images if slot.source]
        if dropped:
            plan = without_slots(plan, dropped)
        return io.NodeOutput({**project, "plan": plan.model_dump(mode="json"), "images": entries})
