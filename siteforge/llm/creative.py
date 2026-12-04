# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""LLM call 3 (creative mode): bespoke markup and CSS for a few sections, checked and repaired before use."""
import json
from pathlib import Path

from ..builder.creative import check_creative
from ..schemas.creative import Creative, redesignable
from ..schemas.manifest import ManifestImage
from ..schemas.plan import Plan
from .ollama_client import LLMConfig, chat_json

PROMPTS = Path(__file__).resolve().parent / "prompts"


def write_creative(cfg: LLMConfig, plan: Plan, images: list[ManifestImage]) -> Creative:
    """Raises OllamaError when the model cannot produce markup that passes the checks."""
    system = (PROMPTS / "creative.md").read_text(encoding="utf-8")
    files = {m.slot_id: m.file for m in images}

    def resolve(obj):
        """Slot ids in the section data become the {src, alt} the markup must use."""
        if isinstance(obj, dict):
            return {k: {"src": files[v], "alt": plan.slot(v).alt} if k == "image" and v else resolve(v) for k, v in obj.items()}
        if isinstance(obj, float) and obj.is_integer():
            return int(obj)
        return [resolve(v) for v in obj] if isinstance(obj, list) else obj

    offered = [resolve(s.model_dump(mode="json", exclude_defaults=True)) for s in redesignable(plan)]
    t = plan.site.theme
    user = (f"Site: {plan.site.name}, {plan.site.tagline}\nTemplate: {plan.site.template}, motion {t.motion}, "
            f"radius {t.radius}px, fonts {t.fonts.heading} / {t.fonts.body}\nPalette: {t.colors.model_dump_json()}\n"
            f"Language: {plan.site.language}\n\nSections you may redesign:\n{json.dumps(offered, ensure_ascii=False, indent=1)}")
    return chat_json(cfg, system, user, Creative, lambda c: check_creative(c, plan, images)[1])
