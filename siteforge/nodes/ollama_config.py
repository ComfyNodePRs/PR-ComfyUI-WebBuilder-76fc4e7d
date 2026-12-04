# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from comfy_api.latest import io

from ..llm.ollama_client import LLMConfig, OllamaError, check, list_models
from . import LLM

DEFAULT_URL = "http://127.0.0.1:11434"
PREFERRED = ("qwen3-coder:30b", "qwen3:30b", "qwen3.8:27b", "qwen3.8:latest", "qwen2.5-coder:32b")


def model_options() -> list[str]:
    try:
        return list_models(DEFAULT_URL, timeout=1) or list(PREFERRED)
    except OllamaError:
        return list(PREFERRED)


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
                               tooltip="Installed Ollama model; a 30B-class coder model gives the best plans."),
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
        check(cfg)
        return io.NodeOutput(cfg)
