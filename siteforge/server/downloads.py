# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""Downloads the model files SiteForge's workflows list (the `properties.models` entries in example_workflows/) into
ComfyUI's model folders, one at a time. Nothing else can be fetched: the browser only names files. A file listed with
several links (the same bytes in a gated and an open repo) tries them in turn; gated Hugging Face repos use the token
from HF_TOKEN or `hf auth login`. A broken download resumes."""
import asyncio
import json
import os
from pathlib import Path

import aiohttp
import folder_paths

PACK = Path(__file__).resolve().parents[2]
HF = "https://huggingface.co/"


class Gated(Exception):
    pass


def _workflow_models() -> dict[str, tuple[str, list[str]]]:
    found = {}

    def walk(o):
        if isinstance(o, dict):
            props = o.get("properties")
            if isinstance(props, dict):
                for m in props.get("models", []):
                    urls = found.setdefault(m["name"], (m["directory"], []))[1]
                    if m["url"] not in urls:
                        urls.append(m["url"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for f in (PACK / "example_workflows").glob("*.json"):
        walk(json.loads(f.read_text(encoding="utf-8")))
    return found


CATALOG = _workflow_models()
status: dict[str, dict] = {}  # name -> {"state": queued|downloading|error, "done", "total", "error"}
_pending: list[str] = []
RETRY_WAIT = 5  # seconds
_cancel = False
_worker: asyncio.Task | None = None


def _folder(directory: str) -> Path:
    """The folder named after the model type (diffusion_models, not the legacy unet), or the first one."""
    paths = folder_paths.get_folder_paths(directory)
    return Path(next((p for p in paths if Path(p).name == directory), paths[0]))


def installed(name: str) -> bool:
    return folder_paths.get_full_path(CATALOG[name][0], name) is not None


def _hf_token() -> str | None:
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    file = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "token"
    return file.read_text(encoding="utf-8").strip() if file.is_file() else None


async def _download(name: str, url: str):
    target = _folder(CATALOG[name][0]) / name
    part = target.with_name(name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)
    state = status[name]
    start = part.stat().st_size if part.is_file() else 0
    headers = {"Range": f"bytes={start}-"} if start else {}
    token = _hf_token()
    if token and url.startswith(HF):
        headers["Authorization"] = f"Bearer {token}"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_read=300)) as session:
        async with session.get(url, headers=headers) as r:
            if r.status in (401, 403):
                repo = "/".join(url[len(HF):].split("/")[:2])
                raise Gated(f"needs a Hugging Face login: accept the licence on {HF}{repo}, then set HF_TOKEN or run `hf auth login`")
            r.raise_for_status()
            if r.status != 206:
                start = 0
            state.update(state="downloading", done=start, total=start + (r.content_length or 0))
            with open(part, "ab" if start else "wb") as f:
                async for chunk in r.content.iter_chunked(1 << 20):
                    if _cancel:
                        raise asyncio.CancelledError
                    f.write(chunk)
                    state["done"] += len(chunk)
    part.replace(target)


async def _fetch(name: str):
    gated = None
    for url in CATALOG[name][1]:
        for attempt in range(5):  # a dropped connection resumes from the .part file
            try:
                return await _download(name, url)
            except Gated as e:
                gated = gated or e
                break
            except (aiohttp.ClientConnectionError, aiohttp.ClientPayloadError, TimeoutError):
                if attempt == 4:
                    raise
                await asyncio.sleep(RETRY_WAIT)
    raise gated


async def _work():
    global _worker
    while _pending:
        name = _pending.pop(0)
        try:
            await _fetch(name)
            del status[name]
        except asyncio.CancelledError:
            status.pop(name, None)
        except Exception as e:
            status[name] = {"state": "error", "error": f"{name}: {e}"}
    _worker = None


def queue(names: list[str]):
    global _worker, _cancel
    _cancel = False
    for name in names:
        if name in CATALOG and name not in _pending and status.get(name, {}).get("state") != "downloading" and not installed(name):
            _pending.append(name)
            status[name] = {"state": "queued"}
    if _pending and _worker is None:
        _worker = asyncio.get_running_loop().create_task(_work())


def cancel():
    """Stops the running download (its .part file stays, so a later download resumes) and drops the queue."""
    global _cancel
    _cancel = True
    for name in _pending:
        status.pop(name, None)
    _pending.clear()


def listing() -> list[dict]:
    return [{"name": name, "directory": directory, "installed": installed(name), **status.get(name, {})}
            for name, (directory, urls) in CATALOG.items()]
