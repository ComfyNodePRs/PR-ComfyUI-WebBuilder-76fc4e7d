# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""SITEFORGE_PROJECT is a plain dict passed between the nodes. Nodes return an updated copy, never mutate it:

    run_dir  absolute path of output/siteforge/<slug>-<date>-<time>/
    brief    {prompt, site_type, style, language, image_count, company_name, colors, logo_colors, effects, references}
    prd      validated prd.json as a dict, or None until the PRD Writer runs
    plan     validated plan.json as a dict, or None until a planner or pasted plan_json sets it
    images   manifest entries (ManifestImage dicts) for slots that have a real image
    video    ManifestVideo dict for the plan's video, or None
    logo     ManifestLogo dict the site shows: the Brief's own logo or the first generated one; None for the text mark
    logos    ManifestLogo dicts of every generated candidate

SITEFORGE_LLM is an LLMConfig.

SITEFORGE_REFERENCES is a list of the user's pictures and videos, in grid order:
    {tag (@image1, @video1 ...), kind (image | video), path (in ComfyUI's input folder), width, height, description,
     poster (a video's middle frame as a PIL image)}

SITEFORGE_REFERENCE is the picture one generated image is based on, as a [1, H, W, 3] IMAGE tensor, or None.
"""
from pathlib import Path

import comfy.model_management
import folder_paths
from comfy_api.latest import io

Project = io.Custom("SITEFORGE_PROJECT")
LLM = io.Custom("SITEFORGE_LLM")
References = io.Custom("SITEFORGE_REFERENCES")
Reference = io.Custom("SITEFORGE_REFERENCE")


def out_root() -> Path:
    return Path(folder_paths.get_output_directory()) / "siteforge"


def free_vram():
    """Unload ComfyUI's models before an LLM call, so Ollama gets the whole GPU (a re-run would otherwise still hold
    the previous run's image model)."""
    comfy.model_management.unload_all_models()
    comfy.model_management.soft_empty_cache()
