# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pydantic import ValidationError


def describe_errors(e: ValidationError) -> str:
    """One `field.path: message` line per error, short enough for a node error or an LLM retry prompt."""
    return "\n".join(f"{'.'.join(map(str, err['loc'])) or '(root)'}: {err['msg']}" for err in e.errors(include_url=False))
