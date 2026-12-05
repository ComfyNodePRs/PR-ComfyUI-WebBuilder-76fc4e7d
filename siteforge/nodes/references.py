# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import dataclasses
import json
import shutil
from io import BytesIO
from pathlib import Path

import av
import folder_paths
from comfy_api.latest import InputImpl, Types, io
from PIL import Image, ImageOps

from ..llm.ollama_client import describe_images
from . import LLM, References, free_vram
from .ollama_config import VISION_DEFAULT, pull_if_missing, vision_options

IMAGES = (".png", ".jpg", ".jpeg", ".webp")
VIDEOS = (".mp4", ".webm", ".mov", ".mkv")


def middle_frame(path: Path) -> Image.Image:
    with av.open(str(path)) as container:
        if container.duration:
            container.seek(container.duration // 2)
        return next(container.decode(video=0)).to_image()


def _jpeg(img: Image.Image) -> bytes:
    small = img.convert("RGB")
    small.thumbnail((1024, 1024))
    buf = BytesIO()
    small.save(buf, "JPEG", quality=88)
    return buf.getvalue()


def save_references(references: list[dict], run_dir: Path) -> list[dict]:
    """Copy the references into the run's references/ folder as image<n>.<ext>, and video<n>.mp4 (H.264, so every browser
    plays it) with its middle frame as video<n>.webp. Returns the brief's entries: tag, kind, file and poster
    (run-relative), width, height, description."""
    entries = []
    for r in references:
        (run_dir / "references").mkdir(exist_ok=True)
        name = r["tag"][1:]
        entry = {k: r[k] for k in ("tag", "kind", "width", "height", "description")}
        if r["kind"] == "image":
            entry["file"] = f"references/{name}{Path(r['path']).suffix.lower()}"
            shutil.copyfile(r["path"], run_dir / entry["file"])
        else:
            entry["file"], entry["poster"] = f"references/{name}.mp4", f"references/{name}.webp"
            InputImpl.VideoFromFile(r["path"]).save_to(str(run_dir / entry["file"]), format=Types.VideoContainer.MP4,
                                                        codec=Types.VideoCodec.H264)
            r["poster"].save(run_dir / entry["poster"], quality=85)
        entries.append(entry)
    return entries


class SiteForgeReferences(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        models = vision_options()
        return io.Schema(
            node_id="SiteForgeReferences",
            display_name="SiteForge References",
            category="Geekatplay Studio/SiteForge",
            description="Your own pictures and videos for the site. Drop them on the grid or browse, drag to reorder. The Brief's "
                        "prompt names them @image1, @image2 ... and @video1, @video2 ... in grid order, for example "
                        "'use @image1 as the hero' or 'show @video1 to @video3 in a video gallery'.",
            inputs=[
                io.String.Input("files", default="[]",
                                tooltip="Set by the grid: the files, in order, from ComfyUI's input/siteforge folder."),
                LLM.Input("llm", optional=True,
                          tooltip="Settings from SiteForge Ollama Config. With it, a vision model describes each reference, "
                                  "so the planners know what it shows."),
                io.Combo.Input("vision_model", options=models, default=VISION_DEFAULT if VISION_DEFAULT in models else models[0],
                               optional=True,
                               tooltip="Installed Ollama model that takes pictures. huihui_ai/qwen2.5-vl-abliterated:7b at the end "
                                       "is an uncensored build: when it is not installed yet, Ollama downloads it (about 6 GB) "
                                       "on the first run."),
            ],
            outputs=[References.Output(display_name="references")],
        )

    @classmethod
    def validate_inputs(cls, vision_model=None):
        # The list comes from the server; a model it lacks is reported by Ollama when the node runs.
        return True

    @classmethod
    def execute(cls, files, llm=None, vision_model=VISION_DEFAULT) -> io.NodeOutput:
        root = Path(folder_paths.get_input_directory()).resolve()
        refs, stills, counts = [], [], {"image": 0, "video": 0}
        for name in json.loads(files):
            path = (root / name).resolve()
            ext = path.suffix.lower()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"Reference {name!r} is not a file in ComfyUI's input folder.")
            if ext not in IMAGES + VIDEOS:
                raise ValueError(f"{name}: references must be pictures ({', '.join(IMAGES)}) or videos ({', '.join(VIDEOS)}).")
            kind = "image" if ext in IMAGES else "video"
            counts[kind] += 1
            if kind == "image":
                with Image.open(path) as im:
                    still = ImageOps.exif_transpose(im)
            else:
                still = middle_frame(path)
            stills.append(still)
            refs.append({"tag": f"@{kind}{counts[kind]}", "kind": kind, "path": str(path), "width": still.width,
                         "height": still.height, "description": "", "poster": still if kind == "video" else None})
        if llm is not None and refs:
            free_vram()
            pull_if_missing(llm.url, vision_model)
            for r, text in zip(refs, describe_images(dataclasses.replace(llm, model=vision_model), [_jpeg(s) for s in stills])):
                r["description"] = text
        return io.NodeOutput(refs)
