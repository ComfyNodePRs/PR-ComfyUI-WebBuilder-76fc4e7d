# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""manifest.json: one record per image written into the site folder, plus the optional video and the logos."""
from pydantic import BaseModel, ConfigDict


class ManifestImage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slot_id: str
    file: str  # relative to the site folder, e.g. images/hero_bg.webp
    width: int
    height: int
    prompt: str
    seed: int | None = None
    model: str
    has_alpha: bool = False


class ManifestVideo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slot_id: str  # the image slot it animates; that image is its poster and reduced-motion fallback
    file: str  # media/<slot_id>.mp4, or media/<slot_id>.webp for an animated image
    width: int
    height: int


class ManifestLogo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file: str  # logos/logo-<n>.png, or logos/logo.png for the user's own
    width: int
    height: int
    wordmark: bool  # the logo shows the site name, so the header does not repeat it as text


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    images: list[ManifestImage] = []
    video: ManifestVideo | None = None
    logo: ManifestLogo | None = None  # the one the site shows
    logos: list[ManifestLogo] = []  # every generated candidate, for picking another one later
