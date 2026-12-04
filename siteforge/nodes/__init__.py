# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""SITEFORGE_PROJECT is a plain dict passed between the nodes. Nodes return an updated copy, never mutate it:

    run_dir  absolute path of output/siteforge/<slug>-<date>-<time>/
    brief    {prompt, site_type, style, language, image_count, company_name, logo_colors}
    prd      validated prd.json as a dict, or None until the PRD Writer runs
    plan     validated plan.json as a dict, or None until a planner or pasted plan_json sets it
    images   manifest entries (ManifestImage dicts) for slots that have a real image
    video    ManifestVideo dict for the plan's video, or None
    logo     ManifestLogo dict the site shows: the Brief's own logo or the first generated one; None for the text mark
    logos    ManifestLogo dicts of every generated candidate

SITEFORGE_LLM is an LLMConfig.
"""
from pathlib import Path

import comfy.model_management
import folder_paths
from comfy_api.latest import io

Project = io.Custom("SITEFORGE_PROJECT")
LLM = io.Custom("SITEFORGE_LLM")


def out_root() -> Path:
    return Path(folder_paths.get_output_directory()) / "siteforge"


def free_vram():
    """Unload ComfyUI's models before an LLM call, so Ollama gets the whole GPU (a re-run would otherwise still hold
    the previous run's image model)."""
    comfy.model_management.unload_all_models()
    comfy.model_management.soft_empty_cache()
