# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import asyncio
import importlib
import sys
import types
from pathlib import Path

import pytest
from aiohttp import web

BLOB = bytes(range(256)) * 5000
PACK = Path(__file__).resolve().parents[1]


@pytest.fixture
def downloads(tmp_path, monkeypatch):
    """siteforge.server.downloads with ComfyUI's folder_paths faked onto tmp_path (unet first, as in ComfyUI)."""
    fake = types.ModuleType("folder_paths")
    fake.get_folder_paths = lambda d: [str(tmp_path / "unet"), str(tmp_path / d)] if d == "diffusion_models" else [str(tmp_path / d)]
    fake.get_full_path = lambda d, name: next((str(p) for p in map(lambda f: tmp_path / f / name, ("unet", d)) if p.is_file()), None)
    monkeypatch.setitem(sys.modules, "folder_paths", fake)
    monkeypatch.delitem(sys.modules, "siteforge.server.downloads", raising=False)
    downloads = importlib.import_module("siteforge.server.downloads")
    monkeypatch.setenv("HF_TOKEN", "test-token")
    return downloads


async def serve(handler):
    app = web.Application()
    app.router.add_get("/{repo}/{name}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    return runner, f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/"


async def blob(request):
    assert request.headers["Authorization"] == "Bearer test-token"
    start = int(request.headers.get("Range", "bytes=0-")[6:-1])
    return web.Response(body=BLOB[start:], status=206 if start else 200)


def run(downloads, handler, names, repos=("org",)):
    async def go():
        runner, base = await serve(handler)
        downloads.HF = base
        for name in names:
            downloads.CATALOG[name] = ("diffusion_models", [f"{base}{repo}/{name}" for repo in repos])
        downloads.queue(names)
        while downloads._worker:
            await asyncio.sleep(0.01)
        await runner.cleanup()
    asyncio.run(go())


def test_catalog_lists_every_workflow_model(downloads):
    assert downloads.CATALOG["flux3-image-klein-int8-convrot.safetensors"][0] == "diffusion_models"
    assert downloads.CATALOG["ltx-2.5-video-vae-bf16.safetensors"][0] == "vae"


def test_only_catalog_files_are_queued(downloads):
    async def go():
        downloads.queue(["../../evil.safetensors"])
    asyncio.run(go())
    assert downloads._pending == [] and downloads.status == {}


def test_download_lands_in_the_folder_named_after_the_type(downloads, tmp_path):
    run(downloads, blob, ["a.safetensors"])
    assert (tmp_path / "diffusion_models" / "a.safetensors").read_bytes() == BLOB
    assert downloads.installed("a.safetensors") and downloads.status == {}


def test_broken_download_resumes(downloads, tmp_path):
    part = tmp_path / "diffusion_models" / "b.safetensors.part"
    part.parent.mkdir(parents=True)
    part.write_bytes(BLOB[:1000])
    run(downloads, blob, ["b.safetensors"])
    assert (tmp_path / "diffusion_models" / "b.safetensors").read_bytes() == BLOB


def test_dropped_connection_resumes(downloads, tmp_path, monkeypatch):
    monkeypatch.setattr(downloads, "RETRY_WAIT", 0)
    calls = []

    async def flaky(request):
        calls.append(request.headers.get("Range"))
        if len(calls) > 1:
            return await blob(request)
        response = web.StreamResponse(headers={"Content-Length": str(len(BLOB))})
        await response.prepare(request)
        await response.write(BLOB[:4096])
        request.transport.close()
        return response
    run(downloads, flaky, ["d.safetensors"])
    assert (tmp_path / "diffusion_models" / "d.safetensors").read_bytes() == BLOB
    assert calls[0] is None and calls[1] == "bytes=4096-"

def test_gated_link_falls_back_to_the_open_copy(downloads, tmp_path):
    async def gated_or_open(request):
        return web.Response(status=401) if request.match_info["repo"] == "gated" else await blob(request)
    run(downloads, gated_or_open, ["e.safetensors"], repos=("gated", "open"))
    assert (tmp_path / "diffusion_models" / "e.safetensors").read_bytes() == BLOB


def test_gated_repo_says_how_to_log_in(downloads, tmp_path):
    async def gated(request):
        return web.Response(status=401)
    run(downloads, gated, ["c.safetensors"])
    error = downloads.status["c.safetensors"]["error"]
    assert "Hugging Face login" in error and "org/c.safetensors" in error and "HF_TOKEN" in error
    assert not (tmp_path / "diffusion_models" / "c.safetensors").exists()


def test_uncensored_workflow_needs_no_login(downloads):
    """The uncensored workflow lists no gated (black-forest-labs, Lightricks) link and no FLUX 3 Klein file."""
    wf = (PACK / "example_workflows" / "SiteForge - one prompt to website (uncensored).json").read_text(encoding="utf-8")
    assert "flux3" not in wf and "black-forest-labs" not in wf and "Lightricks/" not in wf
    assert {"Chroma1-HD-fp8mixed.safetensors", "ltx25_uncensored_v1.1-int8.safetensors"} <= set(downloads.CATALOG)
