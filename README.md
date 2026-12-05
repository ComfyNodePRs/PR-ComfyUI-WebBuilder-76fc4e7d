# ComfyUI-WebBuilder (SiteForge)

**By [Geekatplay Studio](https://geekatplay.com) - Vladimir Chopine**

Turn one sentence into a finished website inside ComfyUI, fully local. A local LLM (through Ollama) writes the brand,
palette, site map, copy and layout; ComfyUI draws every picture and a set of logos to choose from, and, when you ask
for it, a looping video. The site downloads as a ZIP that opens straight from disk, with no server or build step.

![Sites built by the full workflow: dark-cinematic, light-editorial and sci-fi-glass](docs/templates.webp)

## Features

- **One prompt to a full single-page site**: hero with depth parallax, stats, about, cards, quote, gallery with
  lightbox, testimonials, FAQ, call to action, contact form and footer, plus timeline, pricing, features, a menu,
  steps, a team, a long-form story, illustrated chapters, a catalogue with filter chips, skills and credentials, or
  bookable sessions with the places left, when the subject calls for them.
- **Your prompt decides what is on the page**: "no contact section" leaves it out, "tell it as a story" builds the
  page around a story. Only the hero and the footer (copyright and privacy link) are always there.
- **Sections and layouts chosen for the subject**: a tea house gets a menu with prices and a visit in steps, a
  software tool features and pricing. Each section has two to four layouts (cards as a grid, alternating rows or a
  carousel; quotes as cards, a spotlight or a scrolling marquee), so sites on one template still look different.
- **Seven templates** (`dark-cinematic`, `light-editorial`, `sci-fi-glass`, `soft-organic`, `bold-studio`,
  `warm-craft`, `minimal-luxe`), each with smooth scrolling, scroll
  reveals, reduced-motion support and WCAG AA colours.
- **Logos**: 4 to 8 designs drawn by Ideogram 4 in the brand's name, colours and type, cut out to transparent PNGs.
  Click one above the preview to use it. Or bring your own logo and the palette is built around it.
- **Palettes from the subject, light and dark mode**: four named palettes per site (a cherry blossom tea house gets
  Hanami Dawn, Night Sakura, Matcha and Blossom, Ink and Petal), each with a light and a dark version. Visitors switch
  with the sun/moon button in the header. Pick a palette above the preview, or describe colours in the Brief.
- **Effects that fit the subject**: falling petals, leaves or snow, rising embers or bubbles, fireflies, stars,
  aurora or waves behind the page; a glow, trail, ring or magnetic buttons on the mouse; pictures that wipe, zoom,
  tilt or drift; headlines that split, blur into focus, scramble or shimmer. Picked by the LLM, or by you.
- **Your company name**, used exactly as written on the site and in the logos.
- **Standard parts on every site**: a privacy policy page and a copyright line. They come
  from fixed templates, so the LLM cannot get the legal text, the year or the name wrong.
- **Your own pictures and videos**: drop them on the SiteForge References grid and name them in the prompt: "@image1 is me
  at my workbench, use it in the about section", "play @video1 behind the headline". A vision model reads each one, your
  pictures are used as they are or new ones are made from them ("me as a craftsman, based on @image1"), a logo sketch
  becomes polished logos, and your videos play in a video gallery (click to watch).
- **Models download themselves**: opening a workflow fetches every missing model file into the right
  `ComfyUI/models/` folder, with progress, cancel and resume.
- **Uncensored option**: a workflow with no content filtering in any model: an abliterated Ollama model plans,
  Chroma1-HD draws, an uncensored LTX 2.5 animates. The model menus also list uncensored Ollama models.
- **Video only on request**: say "with a video of waves in the header" and LTX 2.5 (or MiniMax) animates that image
  into a muted loop.
- **Creative mode**: the LLM redesigns two or three sections with its own markup and CSS, checked before use.
- **Offline and private**: fonts and libraries ship inside the site; your brief, plan and site never leave your
  computer. The only downloads are missing model files.

![The full workflow in ComfyUI](docs/workflow.webp)

## Installation

In ComfyUI-Manager, open **Custom Nodes Manager**, search for **SiteForge** and click **Install** (it is on the
[Comfy Registry](https://registry.comfy.org/nodes/comfyui-webbuilder) as `comfyui-webbuilder`). Or with git:

```
cd ComfyUI/custom_nodes
git clone https://github.com/GeekatplayStudio/ComfyUI-WebBuilder
pip install -r ComfyUI-WebBuilder/requirements.txt   # with the Python that runs ComfyUI
```

Then install [Ollama](https://ollama.com/download), run `ollama pull qwen3:30b` (and `ollama pull qwen2.5vl:7b` for
your own pictures in the References workflow), and restart ComfyUI. The model lists also offer uncensored
(abliterated) Ollama models, which Ollama downloads the first time you run with one picked.

[INSTALL.md](INSTALL.md) has the full guide: the right `pip` command for the Windows portable, venv and Desktop
builds, ComfyUI-Manager, every model file with its download link and folder, hardware notes and troubleshooting.

## Make your first site

1. **Start Ollama.** It runs in the background after installation; `ollama list` should show your model.
2. **Open the workflow.** In ComfyUI, choose **Workflow > Browse Templates > ComfyUI-WebBuilder > SiteForge - one
   prompt to website**. Missing models download by themselves into the right folders, with progress in the
   **SiteForge models** panel; the gated FLUX 3 and LTX files need a Hugging Face login once (see
   [INSTALL.md](INSTALL.md#4-download-the-image-models)).
3. **Pick the LLM.** In **SiteForge Ollama Config**, choose your model in `model`. The last entries,
   `huihui_ai/qwen3-coder-abliterated:30b`, `huihui_ai/qwen3-abliterated:30b` and `huihui_ai/dolphin3-abliterated:8b`,
   are uncensored (abliterated) builds; one that is not installed yet is downloaded by Ollama on the first run.
4. **Describe the site** in **SiteForge Brief**:
   - `prompt`: what the site is about, for example *A small-batch coffee roastery in Portland with a cafe, roasting
     classes and beans shipped nationwide*. Add *with a video of the roasting in the about section* if you want a video.
   - `company_name`: your business name, or leave it empty and the LLM invents one.
   - `site_type`, `style`, `language` and `image_count` can stay on their defaults.
   - Already have a logo? Connect a **Load Image** node's IMAGE to `logo` and its MASK to `logo_mask`.
5. **Click Run.** The LLM plans the site (about 1 to 3 minutes), then FLUX 3 Klein draws the images and Ideogram 4 the
   logos (about 30 seconds each on a 24 GB GPU). A first run also loads every model once.
6. **Pick a logo.** The site appears inside **SiteForge Preview & Export**. Click any logo in the strip above the
   preview: the page is rebuilt with it in a second, without running the workflow again.
7. **Export.** **Open in browser** shows the site in a new tab; **Download ZIP** saves it. Unzip it anywhere and open
   `index.html`, or upload the folder to any web host.

![Logo designs for one brief, and the picker above the preview](docs/logos.webp)

Everything for a run is saved in `ComfyUI/output/siteforge/<name>-<date>-<time>/`: `prd.md` and `prd.json` (the
brief), `plan.json` (the layout), `manifest.json` (images, logos, video), `site/` and the ZIP.

## Workflows

They show up under **Workflow > Browse Templates > ComfyUI-WebBuilder** and are in [example_workflows/](example_workflows/):

| Workflow | What it does |
|---|---|
| SiteForge - one prompt to website | The full chain: Ollama planning, FLUX 3 Klein images, Ideogram 4 logos, LTX 2.5 video on request. |
| SiteForge - one prompt to website (MiniMax video) | The same with the MiniMax Hailuo partner node for the video (paid, needs a Comfy account, only called when the prompt asks for a video). |
| SiteForge - website from my images and videos | The full chain plus a References grid: your pictures and videos, named @image1 ... and @video1 ... in the prompt. |
| SiteForge - one prompt to website (uncensored) | The full chain with models that have no content filtering: `huihui_ai/qwen3-abliterated:30b` plans, Chroma1-HD (Apache 2.0) draws, an uncensored LTX 2.5 fine-tune animates. No Hugging Face login needed. |
| SiteForge - quick draft (no images) | LLM planning only, with placeholder art: a site in about a minute, for trying prompts. |
| SiteForge - build from plan (no LLM) | Renders a pasted `plan.json`, for hand edits. |

Any model can replace the ones in the workflows: the prompt-list nodes output prompts, widths and heights, and the
collector nodes take the images back.

## Uncensored sites

FLUX 3 Klein does not filter anything at run time, but its training leaves nudity and adult content out, so it
cannot draw them, whatever the prompt says. The uncensored workflow swaps in models published without that
filtering:

- planning: `huihui_ai/qwen3-abliterated:30b` (pick another uncensored one in Ollama Config if you like);
- pictures: [Chroma1-HD](https://huggingface.co/Comfy-Org/Chroma1-HD), Apache 2.0, at about 1 megapixel and 26 steps
  (slower than Klein; the collector scales each picture to its slot);
- video: [LTX-2.5-uncensored-v1.1](https://huggingface.co/ChrisColeTech/LTX-2.5-uncensored-v1.1-FP8) with its
  uncensored Gemma encoder, prompt enhancer off. It states no licence of its own and derives from LTX 2.5; check the
  LTX-2 Community License before commercial use.

Logos still come from Ideogram 4. You are responsible for what you generate and publish: keep to the law where you
publish and to each model's licence.

## Nodes

All nodes are in the node library under **Geekatplay Studio > SiteForge**.

| Node | Does |
|---|---|
| SiteForge Ollama Config | Server url, model (installed models in a list, then three uncensored ones that download when picked), temperature, context size, seed, think. Checks the server and model when it runs. |
| SiteForge References | A grid of your pictures and videos: drop or browse to add, drag to reorder, x to remove. Tags them @image1 ... and @video1 ... in grid order; with an llm, a vision model describes each. |
| SiteForge Brief | Prompt, site type, style, language, image count, company name, colour wishes, effects, your own logo and references (optional). Creates the run folder. |
| SiteForge PRD Writer | LLM call 1: brand, audience, tone, template, four palettes, effects, fonts, image style, logo symbol ideas, site map and the video decision. Saves `prd.json` and `prd.md`. |
| SiteForge Layout Planner | LLM call 2: every section's copy, navigation, SEO, translated UI labels and one prompt per image. Saves `plan.json`. |
| SiteForge Image Prompt List | One list item per image slot to generate: prompt, negative, width, height, slot id, and the reference picture it is made from (or none). Logo candidates from your sketch follow the slots. |
| SiteForge Reference Latent | Before the sampler: hands FLUX 3 Klein the picture an image is made from (encoded at about 1 MP). Images made from nothing pass through. |
| SiteForge Image Collector | Saves each image as WebP at its slot's size. With a background-removal model it cuts out the hero foreground for parallax. Logo candidates from your sketch become the site's logos. |
| SiteForge Logo Prompt List | One Ideogram 4 JSON caption per logo design: side by side, stacked, lettering, badge, monogram, line art. Stops when the Brief has your logo or the PRD a logo sketch. |
| SiteForge Logo Collector | Cuts each logo out of its flat background into a transparent PNG; the site shows the first until you pick another. |
| SiteForge Video Source | The image the plan's video animates, a motion prompt and a size, for LTX, MiniMax or any image-to-video chain. Stops the chain when the plan has no video. |
| SiteForge Video Collector | Saves the clip as `media/<slot>.mp4` (muted, looping) or an animated WebP. Only asks for the video when the plan has one. |
| SiteForge Site Builder | Renders `site/`: `index.html`, `privacy.html`, CSS, JS, fonts. `mode` creative adds LLM call 3. |
| SiteForge Preview & Export | Writes the ZIP, shows the site in the node with the logo, palette, start mode and effect pickers, Open in browser and Download ZIP. |

PRD Writer, Layout Planner and Site Builder each take a pasted JSON (`prd_json`, `plan_json`, `creative_json`) that
replaces their LLM call, so a step can be re-run or hand-edited. Every LLM reply is validated against a schema; a bad
one goes back to the model with the errors, up to 2 more times.

## Logos

The PRD Writer suggests three symbol ideas drawn from the subject (for a roastery, "a coffee bean whose centre line is
a rising wisp of steam"). The Logo Prompt List turns them into [Ideogram 4](https://huggingface.co/Comfy-Org/Ideogram-4)
JSON captions with the brand name, the site palette and a typeface matching the heading font, in up to eight
layouts. Each logo is drawn on the site's own background colour; the Logo Collector unmixes that colour from every
pixel, so edges and letter holes come out cleanly transparent. All candidates are saved in `site/logos/` and
included in the ZIP.

Logos are drawn for the site's background: a logo with light lettering for a dark site will not show on white
paper. With your own logo connected to the Brief, no logos are generated, the palette is built around the logo's
colours, and a wide logo is taken to spell out the name (otherwise the name is shown next to it).

## Palettes and light/dark mode

![Palette and start mode pickers above the preview: Hanami Dawn in light mode, Night Sakura in dark mode](docs/palettes.webp)

The PRD Writer names four palettes drawn from the subject, at least one light and one dark; the first suits the
template and is used until you pick another. Brief's optional `colors` input ("soft pink and moss green", "no
purple") steers the first two; your own logo's colours steer all four.

Every site ships both modes. The other mode is derived from the picked palette with the same hues, and all text and
button colours are checked for WCAG AA contrast in both. The sun/moon button in the header switches mode and
remembers the visitor's choice; until they press it the site follows "Visitors start in": their system setting
(default), light or dark. A logo that would vanish on one mode's background is shown inverted in that mode.

Above the preview, a click on a palette or a start mode rebuilds the site and the ZIP at once, with no queue. The
choice is saved in `plan.json` (`theme.colors`, `theme.start`) and kept when the workflow runs again with the same
palettes.

## Effects

The PRD Writer picks four effects from the subject, and the Brief's `background_effect`, `mouse_effect`,
`image_effect` and `text_effect` inputs override any of them (`auto` leaves it to the LLM). The menus above the
preview switch them at once, like the palettes.

| Effect | Options |
|---|---|
| Background | `petals`, `leaves`, `snow`, `embers`, `bubbles`, `fireflies` (particles over the page), `stars`, `aurora`, `waves` (behind it), `none` |
| Mouse | `glow` (soft light), `trail` (the background's particles, or sparks), `ring`, `magnetic` (buttons lean towards the pointer), `none` |
| Images | `rise`, `wipe` (open like a curtain), `zoom` (settle from a close crop), `tilt` (3D towards the pointer), `kenburns` (slow pan and zoom) |
| Headlines | `rise`, `split` (word by word), `blur` (into focus), `scramble` (letters decode), `shimmer` (a light sweeps through) |

Particles and swells take the palette's primary and accent and follow light and dark mode; particles step out of
the pointer's way. Mouse effects run only with a mouse. With reduced motion set, nothing moves: the stars and waves
show a still frame and everything else is off. Plans from before effects keep their template's look (`sci-fi-glass`
its starfield, `dark-cinematic` its image wipe).

## Sections and layouts

The PRD Writer builds the site map from your prompt first and the subject second: sections you ask for are in it,
sections you reject are not, and a page you describe ("tell it as a story", "short and simple") gets that shape.
Otherwise it picks 8 to 12 sections for the subject. Only the hero (first) and the footer (last) are always there.
`menu` lists items with prices and tags, `steps` a numbered process, `team` people with portraits (or initials),
`story` long-form text (an author's note, a founder's story) opened by a drop cap, `chapters` a story told in
numbered, illustrated steps, `catalogue` a shop's range, an artist's works or a school's courses, which visitors narrow
down with filter chips (one per category the items are tagged with; without JavaScript every item shows), `skills`
chips grouped by kind (software, specialties, languages) with credentials beside them (awards, certifications,
clients, each with issuer and year), `signup` dated sessions with a bar of the places taken ("3 spots left", "Last
spot", "Fully booked") and a booking form in which full sessions cannot be picked (a demo form, like the contact
form: it sends nothing).

| Section | Layouts (first is the default) |
|---|---|
| `about_split` | `split`, `overlap` (text card over the picture), `wide` (picture across the page, text in two columns) |
| `card_grid` | `grid`, `rows` (picture and text alternating sides), `carousel` (swipe or previous/next) |
| `feature_icons` | `grid`, `list`, `bento` (one large tile) |
| `gallery_masonry` | `masonry`, `grid`, `strip` (a swipeable row), `slideshow` (full-bleed, `dark-cinematic`'s default) |
| `testimonials` | `grid`, `spotlight` (one large quote at a time), `marquee` (a slow scrolling row, paused on hover) |
| `faq` | `accordion`, `side` (heading beside the questions) |
| `stats_band` | `band`, `cards` |
| `timeline` | `vertical`, `horizontal` |
| `story` | `side` (heading and opening line beside the text), `column` (one centred reading column) |
| `chapters` | `wide` (a wide picture above each chapter), `alternate` (picture and text swapping sides) |
| `catalogue` | `grid` (picture cards), `rows` (a list with small pictures and the price on the right) |
| `skills` | `groups` (chip groups in columns, credentials below), `split` (heading and credentials beside the chips) |
| `signup` | `split` (sessions beside the form), `stacked` (session cards in a row, the form below) |
| `video_gallery` | `grid`, `feature` (the first video large) |

With reduced motion set, the marquee becomes a plain scrollable row.

## Privacy policy and standard parts

Every site gets `privacy.html`, linked from the footer, with the business name, the contact details from the contact
section and the build date. The text is fixed (not written by the LLM) and states what a generated site does: no
cookies or trackers, and the contact and newsletter forms. It is a starting template, not legal advice: review it
before you publish, especially once you add analytics, real form handling or a shop. The footer shows
"© year name. All rights reserved." in the site language.

The policy is written in the site language. Hand-checked translations ship for English, German, French, Spanish,
Italian, Portuguese, Dutch, Polish, Russian, Ukrainian, Japanese, Korean and Chinese (Simplified), in
`templates/_privacy/`; a code such as `pt-BR` uses `pt`. For any other language the Layout Planner has Ollama
translate the English text once (about 3 minutes with qwen3:30b), checked so every section, list item and placeholder
survives, and stores it in `plan.json` under `privacy`, where you can edit it. To add a language for good, copy
`en.json` to `<code>.json` and translate the strings, keeping `{name}`, `{month}`, `{day}` and `{year}`.

## Video

A video costs minutes of GPU time (or API credits with MiniMax), so a site only gets one when the prompt asks: "with a
video of waves in the header", "drone footage", "a clip of the roasting in the about section". The PRD Writer then
decides where it plays (`hero`, `about` or `quote`) and what moves in the shot; the Layout Planner writes that image as
the clip's first frame. Without a request, no image-to-video node runs at all. The clip replaces its image in place:
muted, looping, with the still as poster; reduced motion shows the still.

## Your pictures and videos

Add SiteForge References and connect it to the Brief's `references`. Drop pictures (PNG, JPEG, WebP) and videos
(MP4, WebM, MOV, MKV) on its grid, or click Browse; they are uploaded to ComfyUI's `input/siteforge/`. Drag a tile to
reorder and click x to remove one. Pictures are tagged `@image1`, `@image2` ... and videos `@video1`, `@video2` ...
in grid order, as shown on each tile.

![The References grid and the video gallery it made](docs/references.webp)

Name them in the prompt: "@image2 is me at my workbench, use it in the about section", "show @image1 large",
"play @video1 behind the headline". With the llm connected, a vision model (`vision_model`: your installed models that
take pictures, default `qwen2.5vl:7b`, then the uncensored `huihui_ai/qwen2.5-vl-abliterated:7b`, which downloads on
the first run) describes each reference first, so the planners know what it shows even when the prompt does not say. The Brief
copies them into the run's `references/` folder; videos become H.264 MP4 so every browser plays them.

- Pictures are shown as they are, cropped to their place, and cost nothing from the image budget. One the planner
  places nowhere joins the gallery.
- "Make me a craftsman at a market stall, based on @image1": the planner gives that image slot `based_on`, and FLUX 3
  Klein edits your picture into the new scene (SiteForge Reference Latent in the Klein subgraph). It counts toward the
  image budget, and the picture it was made from does not join the gallery.
- "@image2 is my logo sketch, use it as the logo prototype": the PRD's `logo_reference` names it, and the Image Prompt
  List adds four logo candidates that Klein redraws from it, in the site's colours and heading type, on the page
  background. The Image Collector cuts them out like the Ideogram logos (pick another one in Preview & Export); the
  Ideogram logo chain does not run, and the sketch is never shown on the page.
- Every video is shown in a `video_gallery` section: posters in a grid (`grid`, or `feature` with the first one
  large); a click plays the clip with sound in a player. A video named for the header plays there instead of a
  generated one, muted and looping, and no image-to-video node runs.

## Creative mode

Set Site Builder's `mode` to `creative` and connect the llm. The LLM picks two or three sections (stats, about, cards,
features, timeline, testimonials, pricing, FAQ or call to action) and writes new markup and CSS for them. The reply is
checked before use: only allowed tags, attributes and classes, every word of the copy kept, every image used, links
only to section ids or full URLs, CSS scoped to those sections. Problems go back to the model; if it still fails, the
site is built from the template alone. Hero, gallery, contact, footer, the parallax quote and a section showing the
video keep their template markup.

![About sections written in creative mode](docs/creative.webp)

## Templates

The PRD Writer picks one from the brief, or Brief's `style` forces it:

| Template | Look | Fits |
|---|---|---|
| `dark-cinematic` | Full-bleed photography, big serif headlines, film grain, image wipes, slideshow gallery | Tourism, travel, film, adventure, nightlife, hotels |
| `light-editorial` | Paper-white pages, split hero, numbered sections, magazine card grid, sticky about image | Restaurants, magazines, portfolios, consultancies, nonprofits |
| `sci-fi-glass` | Dark glass panels, glow, starfield | Software, SaaS, apps, gaming, science |
| `soft-organic` | Rounded panels, arched hero picture, pebble-shaped photos, soft colour blooms, a wave above the footer | Wellness, spas, beauty, florists, tea houses |
| `bold-studio` | Huge uppercase headlines on colour bars, hard frames with offset shadows, a running ticker, colour-block stats | Agencies, fashion, music, sport, festivals |
| `warm-craft` | Paper grain, stamped labels, stitched panels, tilted snapshot photos, hand-drawn underlines | Bakeries, roasters, breweries, farms, makers |
| `minimal-luxe` | Centred hero in a hairline frame, light type, tracked capitals, offset picture frames, slow fades | Jewellery, perfume, boutique hotels, fine dining, real estate |

Each template has its own effects and section layouts for plans that leave them out.

![soft-organic, bold-studio, warm-craft and minimal-luxe](docs/new-templates.webp)

Fonts are open-licence WOFF2 files (latin and latin-ext) and the scripts are MIT-licensed Lenis and Swiper; each ships
inside the site with its licence, and only the files a page uses are copied.

## Without ComfyUI

The builder also runs from the command line on a saved plan:

```
pip install -r requirements.txt
python -m siteforge.cli build examples/lunar-parks/plan.json
python -m siteforge.cli build examples/trattoria/plan.json --creative examples/trattoria/creative.json
```

This writes `output/siteforge/<slug>-<timestamp>/` with `plan.json`, `manifest.json`, `site/` and the ZIP (`--out`
picks another folder). The build runs static checks on every page (one `h1`, alt text, no missing files, no external
scripts, no dead links) and exits with code 1 if any fail. `examples/` holds three sample plans; change `site.template` in one to try another look.

## Plan format

`siteforge/schemas/plan.py` is the contract. Templates only read a validated plan; colours, font names and link
targets are pattern-checked so model output cannot inject CSS or `javascript:` URLs. Section types: `hero_parallax`,
`stats_band`, `about_split`, `card_grid`, `feature_icons`, `parallax_quote`, `gallery_masonry`, `timeline`,
`testimonials`, `pricing`, `faq`, `menu`, `steps`, `team`, `story`, `chapters`, `catalogue`, `skills`, `signup`, `video_gallery`, `cta_band`, `contact`,
`footer`. An image slot's `source` shows a reference picture of the run instead of a generated one, its
`based_on` names the reference picture a generated one is made from, and the `video`'s `source` plays the user's own
video. A section's optional
`layout` must be one of its type's layouts. `theme.palettes` lists the palette options and
`theme.start` the start mode (`system`, `light`, `dark`), `theme.effects` the four effects; plans without them still build. The optional `privacy` field holds the privacy
policy text when the site language has no bundled translation.

## Development

```
pip install -r requirements.txt pytest
pytest tests
```

The tests do not need ComfyUI; `tests/pytest.ini` keeps pytest from importing the pack's `__init__.py`. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## About

SiteForge is made by Geekatplay Studio - Vladimir Chopine. More ComfyUI node packs, tutorials and courses:
[geekatplay.com](https://geekatplay.com). Bugs and ideas: [GitHub issues](https://github.com/GeekatplayStudio/ComfyUI-WebBuilder/issues).

Built sites show only your name and logo. SiteForge is named only in code comments, such as the credit at the top of
`js/main.js`.

## License

MIT, Geekatplay Studio - Vladimir Chopine. Bundled fonts are under the SIL Open Font License and Lenis and Swiper under MIT; their
licence files are in `templates/_fonts/` and `templates/_vendor/` and are copied into every site that uses them.
The models are not part of this pack; each has its own licence on its download page.
