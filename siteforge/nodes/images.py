# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

import numpy as np
import torch
from comfy_api.latest import io
from comfy_extras.nodes_edit_model import ReferenceMultiLatent
from PIL import Image, ImageOps

from ..builder.export import save_reference_image, save_slot_image, slot_prompt, without_slots
from ..builder.logo import prototype_prompts, save_logos
from ..schemas.plan import Plan
from ..schemas.prd import Prd
from . import Project, Reference

LOGO = "logo:"  # slot id prefix of a logo candidate redrawn from the user's sketch; never a section slot id


def project_plan(project) -> Plan:
    if project["plan"] is None:
        raise ValueError("No plan yet: connect this after a Layout Planner (paste a plan.json there to skip the LLM).")
    return Plan.model_validate(project["plan"])


def to_pil(image: torch.Tensor) -> Image.Image:
    """One [H, W, C] image in 0..1 as an RGB or RGBA PIL image."""
    return Image.fromarray((image.clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy())


def load_picture(path: Path) -> torch.Tensor:
    """A run's reference picture as a [1, H, W, 3] IMAGE, upright."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).unsqueeze(0)


class SiteForgeImagePromptList(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeImagePromptList",
            display_name="SiteForge Image Prompt List",
            category="Geekatplay Studio/SiteForge",
            description="One list item per image slot in the plan, so the text-to-image chain after it runs once per image. "
                        "Slots that show one of your reference pictures are left out; images made from one carry it in references. "
                        "When the PRD has a logo prototype, four logo candidates redrawn from it follow the slots.",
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
                Reference.Output("references", display_name="references", is_output_list=True,
                                 tooltip="The picture each image is made from, or none: connect to a SiteForge Reference Latent before the sampler."),
            ],
        )

    @classmethod
    def execute(cls, project, style_suffix) -> io.NodeOutput:
        plan = project_plan(project)
        style = " ".join(s.strip() for s in ((project["prd"] or {}).get("image_style", ""), style_suffix) if s.strip())
        run_dir = Path(project["run_dir"])
        items = [(slot_prompt(s, style), s.negative, s.width, s.height, s.id, s.based_on and load_picture(run_dir / s.based_on))
                 for s in plan.images if s.source is None]
        prd = Prd.model_validate(project["prd"]) if project["prd"] else None
        if prd and prd.logo_reference and project["logo"] is None:
            ref = next(r for r in project["brief"]["references"] if r["tag"] == prd.logo_reference)
            sketch = load_picture(run_dir / ref["file"])
            items += [(prompt, "", w, h, f"{LOGO}{i + 1}", sketch) for i, (prompt, w, h) in
                      enumerate(prototype_prompts(prd.site_name, prd.theme.colors, prd.theme.fonts.heading, (ref["width"], ref["height"])))]
        return io.NodeOutput(*map(list, zip(*items))) if items else io.NodeOutput([], [], [], [], [], [])


class SiteForgeReferenceLatent(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeReferenceLatent",
            display_name="SiteForge Reference Latent",
            category="Geekatplay Studio/SiteForge",
            description="Hands an edit model (FLUX 3 Klein) the picture an image is made from: encodes it at about one megapixel "
                        "and adds it to the conditioning. Images made from nothing pass through unchanged.",
            inputs=[
                io.Conditioning.Input("positive"),
                io.Conditioning.Input("negative"),
                io.Vae.Input("vae"),
                Reference.Input("reference", tooltip="references from the Image Prompt List."),
            ],
            outputs=[io.Conditioning.Output(display_name="positive"), io.Conditioning.Output(display_name="negative")],
        )

    @classmethod
    def execute(cls, positive, negative, vae, reference) -> io.NodeOutput:
        if reference is None:
            return io.NodeOutput(positive, negative)
        out = ReferenceMultiLatent.execute(positive, {"resolution": "resize", "megapixels": 1.0}, negative, vae, {"image1": reference})
        return io.NodeOutput(*out.args[:2])


class SiteForgeImageCollector(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeImageCollector",
            display_name="SiteForge Image Collector",
            category="Geekatplay Studio/SiteForge",
            description="Saves each generated image as WebP at its slot's size and records it in the project; logo candidates "
                        "redrawn from your sketch become the site's logos.",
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
        entries, dropped, logos = [], set(), []
        for image, slot_id in zip(images, slot_ids):
            if slot_id.startswith(LOGO):
                logos.append(to_pil(image[0]))
                continue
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
        project = {**project, "plan": plan.model_dump(mode="json"), "images": entries}
        if logos:
            saved = save_logos(logos, site_dir)
            project |= {"logo": saved[0], "logos": saved}
        return io.NodeOutput(project)
