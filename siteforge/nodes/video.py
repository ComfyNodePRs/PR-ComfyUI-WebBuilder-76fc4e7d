# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import shutil
from pathlib import Path

import numpy as np
import torch
from comfy_api.latest import InputImpl, Types, io
from comfy_execution.graph_utils import ExecutionBlocker
from PIL import Image

from ..builder.export import save_animated_webp
from ..schemas.manifest import ManifestVideo
from . import Project
from .images import project_plan, to_pil

MOTION = ("Slow cinematic camera push-in with gentle natural motion in the scene. "
          "One continuous shot, no cuts, no text, no black frames.")


def video_entry(project) -> dict:
    """The manifest entry of the generated image the plan's video animates."""
    slot = project_plan(project).video.slot
    entry = next((m for m in project["images"] if m["slot_id"] == slot), None)
    if entry is None:
        raise ValueError(f"No generated image for the video slot {slot} yet: connect project from the Image Collector.")
    return entry


class SiteForgeVideoSource(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeHeroVideoSource",
            display_name="SiteForge Video Source",
            category="Geekatplay Studio/SiteForge",
            description="The image the plan's video animates and a motion prompt, for any image-to-video chain (LTX, MiniMax "
                        "and others). When the brief asked for no video, or the site plays one of your own, it stops the chain, "
                        "so nothing after it runs.",
            inputs=[
                Project.Input("project", tooltip="The project from the Image Collector."),
                io.String.Input("motion", multiline=True, default=MOTION,
                                tooltip="How the camera moves; added after the image's prompt and the plan's motion."),
                io.Int.Input("width", default=1344, min=256, max=2048, step=64,
                             tooltip="Video width; the height follows the image's aspect, in steps of 64."),
            ],
            outputs=[
                io.Image.Output("image", display_name="image"),
                io.String.Output("prompt", display_name="prompt"),
                io.Int.Output("width", display_name="width"),
                io.Int.Output("height", display_name="height"),
            ],
        )

    @classmethod
    def execute(cls, project, motion, width) -> io.NodeOutput:
        video = project_plan(project).video
        if video is None or video.source:
            return io.NodeOutput(*[ExecutionBlocker(None)] * 4)
        entry = video_entry(project)
        with Image.open(Path(project["run_dir"]) / "site" / entry["file"]) as im:
            image = torch.from_numpy(np.asarray(im.convert("RGB"), dtype=np.float32) / 255)[None]
        height = max(64, round(width * entry["height"] / entry["width"] / 64) * 64)
        prompt = " ".join(p.strip() for p in (entry["prompt"], video.motion, motion) if p.strip())
        return io.NodeOutput(image, prompt, width, height)


class SiteForgeVideoCollector(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgeVideoCollector",
            display_name="SiteForge Video Collector",
            category="Geekatplay Studio/SiteForge",
            description="Saves the video into the site, where it plays muted and looping in place of its image. Asks for the "
                        "video only when the plan has one, so without a video request the image-to-video chain never runs.",
            inputs=[
                Project.Input("project", tooltip="The project from the Image Collector."),
                io.Video.Input("video", lazy=True, tooltip="The video made from the Video Source's image and prompt."),
                io.Combo.Input("format", options=["mp4", "animated webp"], default="mp4",
                               tooltip="mp4 plays as a video; animated webp works as a plain image (smaller frame rate and size)."),
                io.Boolean.Input("boomerang", default=True,
                                 tooltip="Play forward then backward, so the loop has no jump."),
            ],
            outputs=[Project.Output(display_name="project")],
        )

    @classmethod
    def check_lazy_status(cls, project, format, boomerang, video=None):
        plan_video = project_plan(project).video
        return ["video"] if video is None and plan_video and not plan_video.source else []

    @classmethod
    def execute(cls, project, format, boomerang, video=None) -> io.NodeOutput:
        plan_video = project_plan(project).video
        if plan_video is None or plan_video.source:  # the Site Builder places the user's own video
            return io.NodeOutput({**project, "video": None})
        entry = video_entry(project)
        parts = video.get_components()
        frames = parts.images
        if boomerang:
            frames = torch.cat((frames, frames.flip(0)[1:-1]))
        media = Path(project["run_dir"]) / "site" / "media"
        shutil.rmtree(media, ignore_errors=True)
        media.mkdir(parents=True)
        if format == "mp4":
            rel = f"media/{entry['slot_id']}.mp4"
            InputImpl.VideoFromComponents(Types.VideoComponents(images=frames, frame_rate=parts.frame_rate)).save_to(
                str(media / Path(rel).name), format=Types.VideoContainer.MP4, codec=Types.VideoCodec.H264, crf=23)
            height, width = frames.shape[1:3]
        else:
            rel = f"media/{entry['slot_id']}.webp"
            width, height = save_animated_webp([to_pil(f) for f in frames], float(parts.frame_rate), media / Path(rel).name)
        clip = ManifestVideo(slot_id=entry["slot_id"], file=rel, width=width, height=height)
        return io.NodeOutput({**project, "video": clip.model_dump()})
