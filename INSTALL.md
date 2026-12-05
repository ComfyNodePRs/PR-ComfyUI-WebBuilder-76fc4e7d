# Installing ComfyUI-WebBuilder (SiteForge)

**By [Geekatplay Studio](https://geekatplay.com) - Vladimir Chopine**

This guide takes you from a working ComfyUI to your first generated website. If you only want to try the planner
and the templates, steps 1 to 3 and the **quick draft** workflow are enough: no image models are needed.

## What you need

| | Minimum | Notes |
|---|---|---|
| ComfyUI | a current release (0.47 or newer) | the workflows use ComfyUI's own FLUX 3 Klein, Ideogram 4 and LTX 2.5 subgraphs |
| GPU | NVIDIA, 16 GB VRAM | tested on 24 GB; smaller cards work through ComfyUI's offloading, more slowly |
| System RAM | 32 GB | 64 GB or more makes model swaps faster |
| Disk | about 60 GB for all models | 0 GB for the quick draft; the LLM adds about 18 GB, the vision model about 6 GB, the uncensored workflow about 50 GB more |
| [Ollama](https://ollama.com) | 0.40 or newer | runs the planning LLM on the same machine |
| Python packages | `pydantic`, `jinja2`, `Pillow`, `numpy` | ComfyUI already has `pydantic`, `Pillow` and `numpy`; `jinja2` usually comes with PyTorch |

Everything runs on your computer. SiteForge never sends the brief, the plan or the site anywhere; the only network
calls are the download of missing model files from Hugging Face when you open a workflow (only the files that
workflow lists), Ollama downloading a model the first time you run with one picked in a model list, and the paid
MiniMax node if you choose that workflow.

## 1. Install the node pack

### Option A: git (recommended)

Open a terminal in your ComfyUI folder:

```
cd ComfyUI/custom_nodes
git clone https://github.com/GeekatplayStudio/ComfyUI-WebBuilder
```

Then install the requirements into **the Python that runs ComfyUI**:

| Your ComfyUI | Command (run from the folder that holds `ComfyUI`) |
|---|---|
| Windows portable | `python_embeded\python.exe -m pip install -r ComfyUI\custom_nodes\ComfyUI-WebBuilder\requirements.txt` |
| Manual install with a venv or conda | activate it, then `pip install -r ComfyUI/custom_nodes/ComfyUI-WebBuilder/requirements.txt` |
| ComfyUI Desktop | open the Desktop terminal (bottom panel), then `pip install -r custom_nodes/ComfyUI-WebBuilder/requirements.txt` |

### Option B: ComfyUI-Manager or comfy-cli (Comfy Registry)

SiteForge is on the [Comfy Registry](https://registry.comfy.org/nodes/comfyui-webbuilder). In ComfyUI-Manager open
**Custom Nodes Manager**, search for **SiteForge** and click **Install**. With comfy-cli:
`comfy node install comfyui-webbuilder`. Both install `requirements.txt` for you.

Restart ComfyUI. In the console you should see the pack load without errors, and the node search (double-click the
canvas) should list **SiteForge Brief**, **SiteForge Site Builder** and the other SiteForge nodes. In the node library they
are under **Geekatplay Studio > SiteForge**.

## 2. Install Ollama and a model

1. Download and install Ollama from [ollama.com/download](https://ollama.com/download). It starts in the background
   and listens on `http://127.0.0.1:11434`.
2. Pull a chat model. `qwen3:30b` gave the best results in testing; `qwen3-coder:30b` works too:

   ```
   ollama pull qwen3:30b
   ```

   On a GPU with less than 24 GB, a smaller model such as `qwen3:14b` also works, with simpler copy.
3. For your own pictures (SiteForge References), pull a vision model: `ollama pull qwen2.5vl:7b`.
4. Uncensored (abliterated) models are listed at the end of the menus: `huihui_ai/qwen3-abliterated:30b`,
   `huihui_ai/qwen3-coder-abliterated:30b` and `huihui_ai/dolphin3-abliterated:8b` in Ollama Config, and
   `huihui_ai/qwen2.5-vl-abliterated:7b` in References' `vision_model`. Pick one and Ollama downloads it on the first
   run, or `ollama pull` it beforehand.

SiteForge loads the model for each LLM call and has Ollama unload it right after (`keep_alive: 0`), so the LLM and the
image models take turns on the GPU instead of competing for it.

## 3. Open a workflow

Restart ComfyUI if it was running, then open **Workflow > Browse Templates** and pick **ComfyUI-WebBuilder** in the
list on the left. Six workflows are there:

| Workflow | Models it needs |
|---|---|
| SiteForge - quick draft (no images) | only the Ollama model; placeholder art, a site in about a minute |
| SiteForge - build from plan (no LLM) | nothing; renders a pasted `plan.json` |
| SiteForge - one prompt to website | FLUX 3 Klein, Ideogram 4, BiRefNet, and LTX 2.5 for a video |
| SiteForge - one prompt to website (MiniMax video) | the same without LTX; the video uses the paid MiniMax Hailuo node |
| SiteForge - website from my images and videos | the full workflow's models, plus an Ollama vision model such as `qwen2.5vl:7b` |
| SiteForge - one prompt to website (uncensored) | models without content filtering: `huihui_ai/qwen3-abliterated:30b` (Ollama), Chroma1-HD, Ideogram 4, BiRefNet, and an uncensored LTX 2.5 for a video; no Hugging Face login needed |

The same files are in [example_workflows/](example_workflows/) if you prefer to drag them onto the canvas.

## 4. Download the image models

You don't have to do anything here: when you open a SiteForge workflow, every model file it lists that is missing
downloads into the right `ComfyUI/models/` folder, one after another. The **SiteForge models** panel (bottom right)
shows the progress; reopen it from **Extensions > SiteForge > Models**. **Cancel** stops it, and the next time you
open the workflow it resumes where it stopped (a dropped connection resumes by itself). The full workflow lists the
video models too (about 35 GB); cancel once the image and logo models are in if you never want a video.

The black-forest-labs and Lightricks files are gated. Once: sign in to Hugging Face, accept the licence on
[flux-3-image-klein-comfy](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy) and
[LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5), create a read token under
[Settings > Access Tokens](https://huggingface.co/settings/tokens), and run `hf auth login` (or set `HF_TOKEN`)
before you start ComfyUI. Without it those files show "needs a Hugging Face login" in the panel.

The same list, with links and the folder tree, is in the black **Models** note at the left of the workflow. To
download them yourself, put each file in the folder shown under `ComfyUI/models/`:

**Images (FLUX 3 Klein)**

| File | Folder |
|---|---|
| [flux3-image-klein-int8-convrot.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/diffusion_models/flux3-image-klein-int8-convrot.safetensors) | `diffusion_models` |
| [qwen3vl_4b_int8_convrot.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/text_encoders/qwen3vl_4b_int8_convrot.safetensors) | `text_encoders` |
| [qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/text_encoders/qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors) | `text_encoders` |
| [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors) | `vae` |
| [birefnet.safetensors](https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors) | `background_removal` |

**Logos (Ideogram 4)**, skipped when you give the Brief your own logo

| File | Folder |
|---|---|
| [ideogram4_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/Ideogram-4/resolve/main/diffusion_models/ideogram4_int8_convrot.safetensors) | `diffusion_models` |
| [ideogram4_unconditional_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/Ideogram-4/resolve/main/diffusion_models/ideogram4_unconditional_int8_convrot.safetensors) | `diffusion_models` |
| [qwen3vl_8b_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Qwen3-VL/resolve/main/text_encoders/qwen3vl_8b_fp8_scaled.safetensors) | `text_encoders` |
| `flux2-vae.safetensors` (same file as above) | `vae` |

**Video (LTX 2.5)**, only used when a prompt asks for a video

| File | Folder |
|---|---|
| [ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors](https://huggingface.co/Lightricks/LTX-2.5/resolve/main/diffusion_models/ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors) | `diffusion_models` |
| [gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors](https://huggingface.co/Lightricks/LTX-2.5/resolve/main/text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors) | `text_encoders` |
| [gemma4_e2b_it_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/gemma-4/resolve/main/text_encoders/gemma4_e2b_it_int8_convrot.safetensors) | `text_encoders` |
| [ltx-2.5-video-vae-bf16.safetensors](https://huggingface.co/Lightricks/LTX-2.5/resolve/main/vae/ltx-2.5-video-vae-bf16.safetensors) | `vae` |
| [ltx-2.5-audio-vae-bf16.safetensors](https://huggingface.co/Lightricks/LTX-2.5/resolve/main/vae/ltx-2.5-audio-vae-bf16.safetensors) | `vae` |
| [ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors](https://huggingface.co/Lightricks/LTX-2.5/resolve/main/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors) | `latent_upscale_models` |

**Uncensored workflow.** *SiteForge - one prompt to website (uncensored)* draws with
[Chroma1-HD](https://huggingface.co/Comfy-Org/Chroma1-HD) (Apache 2.0, published uncensored) instead of FLUX 3 Klein,
whose training leaves such content out, and animates with
[LTX-2.5-uncensored-v1.1](https://huggingface.co/ChrisColeTech/LTX-2.5-uncensored-v1.1-FP8), a community fine-tune with
an uncensored Gemma encoder (about 32 GB; it states no licence of its own and derives from LTX 2.5, so check the LTX-2
Community License before commercial use). Its files download by themselves like the others, from open repositories:

| File | Folder |
|---|---|
| [Chroma1-HD-fp8mixed.safetensors](https://huggingface.co/Comfy-Org/Chroma1-HD/resolve/main/split_files/diffusion_models/Chroma1-HD-fp8mixed.safetensors) | `diffusion_models` |
| [t5xxl_fp8_e4m3fn_scaled.safetensors](https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn_scaled.safetensors) | `text_encoders` |
| [ae.safetensors](https://huggingface.co/Comfy-Org/Lumina_Image_2.0_Repackaged/resolve/main/split_files/vae/ae.safetensors) | `vae` |
| [ltx25_uncensored_v1.1-int8.safetensors](https://huggingface.co/ChrisColeTech/LTX-2.5-uncensored-v1.1-FP8/resolve/main/split/diffusion_models/ltx25_uncensored_v1.1-int8.safetensors) | `diffusion_models` |
| [gemma4_12b_ltx25_uncensored-int8.safetensors](https://huggingface.co/ChrisColeTech/LTX-2.5-uncensored-v1.1-FP8/resolve/main/split/text_encoders/gemma4_12b_ltx25_uncensored-int8.safetensors) | `text_encoders` |

The LTX VAEs and upscaler in that repository are byte-identical to Lightricks' files; the downloader saves them under
the official names, and also falls back to them for the main workflow when you have no Hugging Face login.

Any of these can be swapped: feed another text-to-image model the Image Prompt List's prompts, widths and heights,
and send its images to the Image Collector. Logos and video work the same way.

## 5. Check that it works

1. Open **SiteForge - quick draft (no images)**.
2. In **SiteForge Ollama Config**, pick your model in the `model` list (it lists what Ollama has installed).
3. Click **Run**. After a minute or two the site appears inside **SiteForge Preview & Export**.

If that works, open **SiteForge - one prompt to website** and go on with the
[step-by-step guide in the README](README.md#make-your-first-site).

## Updating and removing

- Update: in ComfyUI-Manager, **Update** SiteForge; with git, `cd ComfyUI/custom_nodes/ComfyUI-WebBuilder && git pull`
  and install the requirements again. Restart ComfyUI either way. New models a workflow needs download the next
  time you open it.
- Remove: delete the `ComfyUI/custom_nodes/ComfyUI-WebBuilder` folder. Generated sites stay in
  `ComfyUI/output/siteforge/` and models in `ComfyUI/models/` until you delete them.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Ollama not reachable at http://127.0.0.1:11434` | Start Ollama (open the app, or run `ollama serve`), or set its address in Ollama Config's `url`. |
| The model list in Ollama Config is empty | `ollama pull qwen3:30b`, then reload the page in your browser. |
| `ModuleNotFoundError: No module named 'pydantic'` (or `jinja2`) | The requirements went into a different Python; use the command for your ComfyUI type in step 1. |
| The templates do not show ComfyUI-WebBuilder | Restart ComfyUI after installing; the folder must be directly inside `custom_nodes`. |
| Red "missing model" boxes, or files stuck on Missing | Open **Extensions > SiteForge > Models** and click **Download missing**; when it is done the model lists refresh. Or download the files in step 4 by hand. |
| "needs a Hugging Face login" in the models panel | Accept the licence on the repository it names, run `hf auth login` (or set `HF_TOKEN`), restart ComfyUI and open the workflow again. |
| A download stopped | Open the workflow again or click **Download missing**: it resumes from the `.part` file in the model folder. |
| Out of memory | Lower `image_count` in the Brief and `count` in the Logo Prompt List, close other GPU apps, or start ComfyUI with `--lowvram`. |
| A logo or image has text errors or looks wrong | Click another logo above the preview, or queue again with a new seed in that subgraph. |
