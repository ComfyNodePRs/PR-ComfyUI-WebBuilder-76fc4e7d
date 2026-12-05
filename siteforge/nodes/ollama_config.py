# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import comfy.utils
from comfy_api.latest import io

from ..llm.ollama_client import LLMConfig, OllamaError, check, list_models, pull, vision_models
from . import LLM

DEFAULT_URL = "http://127.0.0.1:11434"
PREFERRED = ("qwen3-coder:30b", "qwen3:30b", "qwen3.8:27b", "qwen3.8:latest", "qwen2.5-coder:32b")
VISION_DEFAULT = "qwen2.5vl:7b"
# Abliterated (refusals removed) builds from the Ollama library, offered even when not installed: picking one downloads it.
UNCENSORED = ("huihui_ai/qwen3-coder-abliterated:30b", "huihui_ai/qwen3-abliterated:30b", "huihui_ai/dolphin3-abliterated:8b")
UNCENSORED_VISION = ("huihui_ai/qwen2.5-vl-abliterated:7b",)


def model_options() -> list[str]:
    try:
        installed = list_models(DEFAULT_URL, timeout=1) or list(PREFERRED)
    except OllamaError:
        installed = list(PREFERRED)
    return installed + [m for m in UNCENSORED if m not in installed]


def vision_options() -> list[str]:
    try:
        installed = vision_models(DEFAULT_URL, timeout=1) or [VISION_DEFAULT]
    except OllamaError:
        installed = [VISION_DEFAULT]
    return installed + [m for m in UNCENSORED_VISION if m not in installed]


def pull_if_missing(url: str, model: str):
    """Download an offered uncensored model the first time it is used, with progress on the node."""
    if model in UNCENSORED + UNCENSORED_VISION and model not in list_models(url, timeout=30):
        bar = comfy.utils.ProgressBar(1)
        pull(url, model, lambda done, total: bar.update_absolute(done, total))


class SiteForgeOllamaConfig(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        models = model_options()
        return io.Schema(
            node_id="SiteForgeOllamaConfig",
            display_name="SiteForge Ollama Config",
            category="Geekatplay Studio/SiteForge",
            description="Connection settings for the local Ollama server. Every call unloads the model afterwards (keep_alive 0).",
            inputs=[
                io.String.Input("url", default=DEFAULT_URL, tooltip="Ollama server address."),
                io.Combo.Input("model", options=models, default=next((m for m in PREFERRED if m in models), models[0]),
                               tooltip="Installed Ollama model; a 30B-class coder model gives the best plans. The huihui_ai "
                                       "...-abliterated models at the end are uncensored builds: one that is not installed "
                                       "yet is downloaded by Ollama on the first run (5-19 GB)."),
                io.Float.Input("temperature", default=0.7, min=0.0, max=2.0, step=0.05,
                               tooltip="Higher writes livelier copy, lower follows the structure more strictly."),
                io.Int.Input("num_ctx", default=32768, min=4096, max=131072, step=1024,
                             tooltip="Context window in tokens; plans need about 16K, 32K leaves room for retries."),
                io.Int.Input("seed", default=0, min=0, max=2**31 - 1, control_after_generate=io.ControlAfterGenerate.fixed,
                             tooltip="Sampling seed; the same seed and brief give the same plan, so a re-queue reuses it. Change it for a variant."),
                io.Boolean.Input("think", default=False, tooltip="Let reasoning models think before answering: slower, sometimes better."),
            ],
            outputs=[LLM.Output(display_name="llm")],
        )

    @classmethod
    def validate_inputs(cls, model):
        # The model list comes from the server; a missing model is reported by execute with the fix.
        return True

    @classmethod
    def execute(cls, url, model, temperature, num_ctx, seed, think) -> io.NodeOutput:
        cfg = LLMConfig(url=url, model=model, temperature=temperature, num_ctx=num_ctx, seed=seed, think=think)
        pull_if_missing(url, model)
        check(cfg)
        return io.NodeOutput(cfg)
