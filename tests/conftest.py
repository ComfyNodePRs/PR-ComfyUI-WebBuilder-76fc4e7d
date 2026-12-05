# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json
from pathlib import Path

import pytest

from siteforge.builder.export import complete_images
from siteforge.builder.render import render_site
from siteforge.schemas.plan import Plan

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "lunar-parks" / "plan.json"


@pytest.fixture
def plan_data():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


@pytest.fixture
def plan(plan_data):
    return Plan.model_validate(plan_data)


@pytest.fixture
def built_site(plan, tmp_path):
    site_dir = tmp_path / "site"
    images = complete_images(plan, [], site_dir)
    render_site(plan, images, site_dir)
    return site_dir, images


@pytest.fixture
def draft_data(plan):
    """The sample plan as the Layout Planner would write it: images inline, no images[] or og_image."""
    data = plan.model_dump(mode="json", exclude={"site", "images", "video", "privacy"})
    slots = {s.id: {"prompt": s.prompt, "alt": s.alt, "reference": "", "based_on": ""} for s in plan.images}
    for s in data["sections"]:
        if "images" in s:
            s["images"] = [slots[i] for i in s["images"]]
        if s.get("image"):
            s["image"] = slots[s["image"]]
        for item in s.get("items", []):
            if item.get("image"):
                item["image"] = slots[item["image"]]
    del data["seo"]["og_image"]
    return data
