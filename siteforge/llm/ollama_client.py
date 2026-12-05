# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""The only way SiteForge talks to an LLM: Ollama /api/chat, with a JSON-schema `format` for the planners and with
pictures for the vision model, and keep_alive 0, so the model unloads before ComfyUI samples images."""
import base64
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from ..schemas import describe_errors

RETRIES = 2
MAX_TOKENS = 16384  # a full plan is 2-8K tokens; the cap stops a model that loops inside the JSON
UNLOAD_WAIT = 30  # seconds


class OllamaError(RuntimeError):
    pass


@dataclass(frozen=True)
class LLMConfig:
    url: str
    model: str
    temperature: float = 0.7
    num_ctx: int = 32768
    seed: int = 0
    think: bool = False


def _request(url: str, path: str, body: dict | None = None, timeout: float = 900, on_line: Callable[[dict], None] | None = None) -> dict | None:
    """One JSON reply, or with `on_line` a streamed reply handed over line by line."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url.rstrip("/") + path, data, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if on_line is None:
                return json.loads(r.read())
            for line in r:
                on_line(json.loads(line))
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        try:
            detail = json.loads(detail)["error"]
        except (ValueError, KeyError):
            pass
        raise OllamaError(f"Ollama at {url} answered {e.code}: {detail}") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise OllamaError(f"Ollama not reachable at {url} ({getattr(e, 'reason', e)}). Start Ollama or fix the url.") from None


def list_models(url: str, timeout: float = 2) -> list[str]:
    return sorted(m["name"] for m in _request(url, "/api/tags", timeout=timeout)["models"])


def vision_models(url: str, timeout: float = 2) -> list[str]:
    """Installed models that take pictures; one Ollama cannot read (it answers 500) is left out."""
    found = []
    for m in list_models(url, timeout):
        try:
            if "vision" in _request(url, "/api/show", {"model": m}, timeout).get("capabilities", []):
                found.append(m)
        except OllamaError:
            pass
    return found


def pull(url: str, model: str, progress: Callable[[int, int], None]):
    """Have the Ollama server download `model` from the Ollama library; progress(completed, total) per file."""
    def on_line(status):
        if "error" in status:
            raise OllamaError(f"Ollama could not download {model}: {status['error']}")
        if status.get("total"):
            progress(status.get("completed", 0), status["total"])
    _request(url, "/api/pull", {"model": model}, timeout=120, on_line=on_line)


def check(cfg: LLMConfig):
    """Fail early with a clear message if the server is down or the model is not installed."""
    models = list_models(cfg.url, timeout=30)  # slow while Ollama is downloading a model
    if cfg.model not in models and f"{cfg.model}:latest" not in models:
        raise OllamaError(f"Model {cfg.model} is not installed in Ollama at {cfg.url}. Run: ollama pull {cfg.model}")


def _wait_unloaded(cfg: LLMConfig):
    """keep_alive 0 unloads after the reply is sent; wait until the model is gone, so an image model loading next
    does not find the GPU still full."""
    names = (cfg.model, f"{cfg.model}:latest")
    end = time.monotonic() + UNLOAD_WAIT
    while time.monotonic() < end and any(m["name"] in names for m in _request(cfg.url, "/api/ps", timeout=5)["models"]):
        time.sleep(0.25)


def chat_json(cfg: LLMConfig, system: str, user: str, model: type[BaseModel],
              extra_check: Callable[[BaseModel], list[str]] = lambda _: [], prepare: Callable[[dict], dict] = lambda d: d) -> BaseModel:
    """Ask for JSON matching `model`. `prepare` may repair the parsed reply before validation. A reply that still
    fails validation or `extra_check` goes back to the model with the errors, up to RETRIES more times."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    errors = ""
    for _ in range(RETRIES + 1):
        reply = _request(cfg.url, "/api/chat", {
            "model": cfg.model,
            "messages": messages,
            "format": model.model_json_schema(),
            "stream": False,
            "keep_alive": 0,
            "think": cfg.think,
            "options": {"temperature": cfg.temperature, "num_ctx": cfg.num_ctx, "seed": cfg.seed, "num_predict": MAX_TOKENS},
        })
        content = reply["message"]["content"]
        if reply.get("done_reason") == "length":
            errors = f"The reply was cut off after {MAX_TOKENS} tokens. Write the JSON once, compactly, without repeating anything."
            content = content[:2000] + " ..."
        else:
            try:
                result = model.model_validate(prepare(json.loads(content)))
                errors = "\n".join(extra_check(result))
            except json.JSONDecodeError as e:
                errors = f"Invalid JSON: {e}"
            except ValidationError as e:
                errors = describe_errors(e)
        if not errors:
            _wait_unloaded(cfg)
            return result
        messages += [{"role": "assistant", "content": content},
                     {"role": "user", "content": f"That JSON has these problems:\n{errors}\nReturn the whole corrected JSON."}]
    raise OllamaError(f"Model returned invalid JSON after {RETRIES + 1} tries:\n{errors}")


DESCRIBE = ("Describe this picture for a web designer in at most two sentences: what it shows (people, objects, place or "
            "artwork) and its style, colours and mood. Say so when it is a logo, a portrait, a product shot or a screenshot.")


def describe_images(cfg: LLMConfig, images: list[bytes]) -> list[str]:
    """One short description per picture (JPEG or PNG bytes) from a vision model, which stays loaded until the last."""
    descriptions = []
    for i, data in enumerate(images):
        reply = _request(cfg.url, "/api/chat", {
            "model": cfg.model,
            "messages": [{"role": "user", "content": DESCRIBE, "images": [base64.b64encode(data).decode()]}],
            "stream": False,
            "keep_alive": 0 if i == len(images) - 1 else "5m",
            "options": {"temperature": 0, "seed": cfg.seed, "num_ctx": 4096},
        })
        descriptions.append(reply["message"]["content"].strip())
    _wait_unloaded(cfg)
    return descriptions
