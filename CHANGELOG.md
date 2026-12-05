# Changelog

## 0.2.0 (2026-12-05)

### Model downloads
- Opening a workflow with SiteForge nodes downloads every model file it lists that is missing into the right
  `ComfyUI/models/` folder, one at a time, with progress in the SiteForge models panel (Extensions > SiteForge >
  Models). Cancel keeps the partial file, a dropped connection resumes, gated Hugging Face repos use the
  `hf auth login` token or `HF_TOKEN`, and a gated file with an identical open copy falls back to it. Only files the
  shipped workflows list can be fetched.

### Layout Planner
- The Layout Planner's JSON schema now has one section slot per site-map entry, each fixed to its type, so the
  model can no longer change the site map's sections or their order. An abliterated model used to write every section
  as a footer and fail all three tries; it now plans on the first. The retry checks for those cases are gone.
- Ollama's model check before a run waits up to 30 s: while Ollama downloads a model it answers slowly.

### Uncensored workflow
- New example workflow *SiteForge - one prompt to website (uncensored)*: `huihui_ai/qwen3-abliterated:30b` plans,
  Chroma1-HD (Apache 2.0) draws the pictures at about 1 MP, and LTX-2.5-uncensored-v1.1 with its uncensored Gemma
  encoder animates the video (prompt enhancer off). Every file comes from an open repository.

## 0.1.0 (2026-12-05, first Comfy Registry release)

### Comfy Registry
- Publisher id `geekatplay` in `pyproject.toml`, and a GitHub Action that publishes to the Comfy Registry
  when `pyproject.toml` changes on main (or when run by hand). It needs the repo secret `REGISTRY_ACCESS_TOKEN`.
- Published to the Comfy Registry as `comfyui-webbuilder` (publisher `geekatplay`); README and INSTALL.md show the
  ComfyUI-Manager and comfy-cli installs.

### Branding
- Every template file carries the Geekatplay Studio credit as a Jinja comment, so it never reaches a page; the
  site's `js/main.js` keeps a one-line credit comment.
- README names the node library folder (Geekatplay Studio > SiteForge) and where a built site names SiteForge.

### Skills and signup sections
- New section `skills`: chips grouped by kind (software, specialties, languages) and credentials with issuer and year
  (layouts `groups`, `split`), for personal sites, freelancers, artists and agencies.
- New section `signup`: dated sessions with price, place and a bar of the places taken ("3 spots left", "Last spot",
  "Fully booked"), and a demo booking form whose session list skips full ones (layouts `split`, `stacked`), for
  workshops, classes, retreats and events.
- New labels `spots_left`, `last_spot`, `full`, `session`, `reserve`.
- INSTALL.md lists the fifth workflow and the vision model.

### Catalogue section
- New section `catalogue`: a shop's range, an artist's works or a school's courses, each item with a picture, a price
  and one or two categories; visitors narrow it down with filter chips (layouts `grid`, `rows`). The PRD Writer picks
  it for shops, makers and many-item portfolios. Under a tight image budget it shrinks to six items, later to four.
- New labels `filter` and `all` (translated with the others).

### Uncensored models
- SiteForge Ollama Config's `model` list ends with three uncensored (abliterated) Ollama models:
  `huihui_ai/qwen3-coder-abliterated:30b`, `huihui_ai/qwen3-abliterated:30b`, `huihui_ai/dolphin3-abliterated:8b`. One
  that is not installed is downloaded by Ollama when the node runs, with progress on the node.
- SiteForge References' `vision_model` is now a list: the installed Ollama models that take pictures, then the
  uncensored `huihui_ai/qwen2.5-vl-abliterated:7b`, downloaded the same way.
- The workflows' Models notes and INSTALL.md list the vision model and the uncensored models.

### Your own pictures and videos
- New node SiteForge References: a grid of your pictures and videos (drop, browse, drag to reorder, remove), tagged
  `@image1` ... and `@video1` ... in grid order for the Brief's prompt. With an llm, a vision model (default
  `qwen2.5vl:7b`) describes each one for the planners. The Brief has a new optional `references` input.
- Reference pictures fill the image slots the planners give them, as they are, outside the image budget; unplaced
  ones join the gallery. The Image Prompt List skips them.
- New section `video_gallery` (layouts `grid`, `feature`): your videos as posters, a click plays one in a player.
  A video asked for in the header can be one of yours; then no image-to-video node runs.
- New workflow "SiteForge - website from my images and videos".
- New pictures made from yours: "me as a craftsman, based on @image1" gives the image slot `based_on`, and FLUX 3 Klein
  edits your picture into the new scene through the new SiteForge Reference Latent node. The Image Prompt List has a
  new `references` output for it.
- A logo sketch becomes logos: "@image2 is my logo sketch" sets the PRD's `logo_reference`; Klein redraws it as four
  candidates in the site's colours, collected by the Image Collector, and the Ideogram logo chain stops.

### Fixes
- "SiteForge - website from my images and videos" loaded as an empty canvas (saved with null fields); rebuilt.

### Your prompt decides the sections
- Only the hero and the footer are required now. Sections the brief asks for are in the site map, sections it
  rejects are left out ("no contact section"), and a page it describes ("tell it as a story") gets that shape.
- New sections `story` (long-form text with a large opening line and a drop cap; layouts `side`, `column`) and
  `chapters` (a story in two to five numbered, illustrated steps; layouts `wide`, `alternate`).
- A video meant for an about or quote section the site map left out plays in the hero instead.

### Fixes
- A hero video was hidden behind the hero's cut-out foreground picture. A hero video now plays alone, the Layout
  Planner asks for one hero picture (the video's first frame) and the foreground picture is no longer drawn.
  Rebuilding a run (any palette or effect click) fixes sites made before.
- A long email address in the footer pushed phone pages sideways; footer links now wrap.

### Four new templates
- `soft-organic` (arched hero picture, pebble-shaped photos, soft colour blooms, a wave above the footer),
  `bold-studio` (huge uppercase headlines on colour bars, hard frames with offset shadows, a running ticker under the
  hero), `warm-craft` (paper grain, stamped labels, stitched panels, tilted snapshot photos, hand-drawn underlines)
  and `minimal-luxe` (centred hero in a hairline frame, light type, tracked capitals, slow fades). Each has its own
  default effects and section layouts, and works in light and dark mode.
- The PRD Writer's guide routes subjects to all seven templates, with fonts and palette advice for each. The Brief's
  `style` menu offers the new looks, and any style other than `auto` now sets the template instead of only hinting.

### Section layouts and subject sections
- New sections `menu` (items with prices, descriptions and tags), `steps` (a numbered process) and `team` (people
  with a portrait, or their initials).
- Sections have layouts: about `split`/`overlap`/`wide`, cards `grid`/`rows`/`carousel`, features
  `grid`/`list`/`bento`, gallery `masonry`/`grid`/`strip`/`slideshow`, testimonials `grid`/`spotlight`/`marquee`,
  FAQ `accordion`/`side`, stats `band`/`cards`, timeline `vertical`/`horizontal`. Saved per section as `layout`;
  plans without it keep each template's default look.
- The PRD Writer chooses the sections from the subject (8 to 12, the core five always included) and a layout for
  each, shown in `prd.md`. The dark-cinematic slideshow gallery is now the `slideshow` layout, available to every
  template.

### Effects
- The PRD Writer picks a background (petals, leaves, snow, embers, bubbles, fireflies, stars, aurora, waves), a mouse
  effect (glow, trail, ring, magnetic), an image effect (rise, wipe, zoom, tilt, Ken Burns) and a headline effect
  (rise, split, blur, scramble, shimmer) from the subject, saved as `theme.effects`.
- Brief: optional `background_effect`, `mouse_effect`, `image_effect` and `text_effect`; anything but `auto` replaces
  the LLM's pick. The Preview & Export node has a menu for each, which rebuilds the site at once.
- One effects engine in `main.js` with the palette's colours in both modes; nothing moves under reduced motion. The
  sci-fi starfield is now its default `stars` background and the dark-cinematic image wipe its default `wipe`, so
  older plans look as before.
- Palettes: the PRD Writer asks for a primary and accent of each palette's own, and an accent that is not a shade
  of its primary. When a local model repeats one anyway, that colour is turned round the colour wheel until it
  differs, instead of failing the run.
- Light mode lays a wash of the page colour over hero and quote photos, so dark text stays readable on pictures
  drawn for a dark site.

### Palettes and light/dark mode
- The PRD Writer names four palettes drawn from the subject, at least one light and one dark, saved in `plan.json`
  as `theme.palettes`. When the model offers only light or only dark ones, the last palette is flipped to the
  other mode rather than failing the run.
- Every site ships a light and a dark mode: the other mode keeps the palette's hues and passes the contrast checks.
  A sun/moon button in the header switches mode and remembers it; until then the site starts in `theme.start`
  (`system` by default, or `light`, `dark`). A logo too faint for a mode's background is shown inverted there.
- The Preview & Export node shows the palettes (light and dark swatches) and a "Visitors start in" switch next to
  the logos. A click rebuilds the site and ZIP through `/siteforge/style/<run>`, which replaces the logo route; a
  rebuild with the same palettes keeps the choice.
- Brief: optional `colors` input for colour wishes, used by the PRD Writer.

### Privacy policy in the site language, model notes, branding
- The privacy policy text moved from the template into `templates/_privacy/<language>.json`, with translations for
  de, es, fr, it, nl, pl, pt, ru, uk, ja, ko and zh. Other languages: the Layout Planner translates the English text
  with Ollama (one extra call) and stores it in `plan.json` as `privacy`; replies that lose a section, a list item or
  a placeholder go back to the model. The date, the "Email" and "Phone" labels and the headings follow the language.
- The full workflows have a Models note in the style of ComfyUI's own templates: every file with its download link,
  grouped by models folder, the folder tree, and the Ollama model. The quick draft workflow lists the Ollama model.
- Branded Geekatplay Studio - Vladimir Chopine: nodes are under Geekatplay Studio > SiteForge in the node library
  (node ids unchanged), and the README, INSTALL, licence and workflow notes carry the credit.

### Logos, company name and standard pages
- New nodes SiteForge Logo Prompt List and SiteForge Logo Collector. The PRD Writer suggests three logo symbols; the
  prompt list builds Ideogram 4 JSON captions in the brand name, palette and heading typeface for up to eight layouts
  (side by side, stacked, lettering, badge, monogram, line art), each on the site's background colour. The collector
  unmixes that colour into transparent PNGs in `site/logos/`.
- The Preview & Export node shows the logos above the preview; a click rebuilds the site with that logo through a
  local route, with no queue, and a later rebuild keeps the choice. The header and footer show the logo instead of
  the palette mark.
- Brief: optional `company_name` (used as written; the PRD Writer may not rename it), and optional `logo` and
  `logo_mask` for your own logo. Its colours steer the palette and no logos are generated.
- Every site gets `privacy.html` from a fixed template (name, contact details, date), linked from the footer, and a
  fixed copyright line with the current year. The Layout Planner no longer writes the copyright (it wrote last
  year's), and labels gained `rights`, `privacy` and `back_home`. A copyright in a hand-written plan is still used.
- Site checks cover every page and links between pages.
- The full workflows have an Ideogram 4 logo group, and BiRefNet carries its download link.
- `INSTALL.md` with install steps per ComfyUI build, every model file and troubleshooting; README rewritten.
- `numpy` added to the requirements (ComfyUI already ships it).

### Video on request
- A video is made only when the brief asks for one. The PRD Writer fills `prd.video` (place `hero`, `about` or
  `quote`, plus the motion) and the plan gets `video` with the image slot it animates; the Layout Planner writes that
  image as the clip's first frame. qwen3:30b decided right on 32 of 32 test briefs, including "drone footage", "no
  video please" and a drone photography studio.
- SiteForge Video Source (was Hero Video Source; node id unchanged) works from the plan's video slot and adds the
  plan's motion to the prompt. Without a video in the plan it blocks its outputs silently, so preview, save and paid
  API nodes in the chain do not run.
- SiteForge Video Collector's `video` input is lazy: it is only evaluated when the plan has a video, so a site
  without one never loads the image-to-video model. Clips are saved as `media/<slot>.mp4` or `.webp`.
- The clip replaces its image in its own section (hero background, about frame, quote background); a gallery that
  reuses the slot keeps the still, so its lightbox still opens. Creative mode leaves that section's markup alone.
- New example workflow with MiniMax Hailuo for the video. The LTX workflow drops the prompt preview inside its
  subgraph, which would have pulled the video chain on every run.

### Phase 6: creative mode and release
- Site Builder `mode` creative: LLM call 3 writes markup and CSS for 2-3 sections (stats, about, cards, features,
  timeline, testimonials, pricing, FAQ, call to action). New optional inputs `mode`, `llm` and `creative_json`;
  saved workflows keep their values.
- The markup is rebuilt from an allowlist of tags, attributes and classes; copy must stay word for word, every
  section image must be used, links must hit section ids or full URLs, and CSS must be scoped to the redesigned
  sections with no `@import`, fonts or outside URLs. Problems go back to the model; after 3 tries the run builds in
  template mode with a warning. Saves `creative.json` and `site/css/creative.css`.
- Creative markup sits inside the page container and collapses to one column below 760 px. Figures never shrink to
  zero width; a parallax box holds its drift layer and, when the model gave it no size, gets the template's 4:5
  frame, so an image can no longer cover the section or vanish.
- The creative prompt's worked example shows its input data next to its output and uses placeholder copy (models
  copied its pasta heading into a trattoria site and invented eyebrows by position).
- Each redesigned section needs at least one CSS rule (a reply once moved all its CSS into a comment), and its
  `<h2>` must hold the section heading (replies swapped the heading into the eyebrow and the paragraph into the h2).
- CLI: `build --creative creative.json`. Each example plan has a `creative.json`.
- README screenshots, install steps and Comfy Registry metadata in `pyproject.toml`.

### Phase 5: templates, motion and polish
- Templates `dark-cinematic` (serif headlines, film grain, image wipes, Swiper slideshow gallery with a slow zoom)
  and `light-editorial` (split hero, numbered section heads, magazine card grid, sticky about image).
- Shared markup, layout and runtime moved to `templates/_base/`; a template overrides files and adds `theme.css.j2`.
- Smooth scrolling with Lenis; fonts (12 open-licence families, latin and latin-ext WOFF2) and the MIT libraries are
  bundled and copied into the site with their licences, only when used.
- Primary and accent colours used as text are mixed towards the text colour until they reach 4.5:1; palettes that
  miss WCAG AA are nudged instead of failing the run.
- PRD Writer: template guide per site type, font pairings per template, and the bg must suit the template's look.
- Layout Planner: sections that show a heading must have one (empty headings left sections without titles).
- Site checks also cover video sources and posters and `url()` files in the CSS.
- Example plans for the two new templates. Lighthouse (mobile): Performance 87-100, Accessibility 100 on all three.

### Phase 4: images and hero video
- Nodes: SiteForge Image Prompt List (list outputs, so a text-to-image chain runs once per slot), SiteForge Image
  Collector (WebP at slot size; optional background-removal model cuts out the hero foreground, replacing the
  planned Parallax Layers node), SiteForge Hero Video Source and SiteForge Video Collector (MP4 or animated WebP).
- The hero plays the video muted and looping over its still image; reduced motion shows the still.
- After each successful call the Ollama client waits until the model has left VRAM, so the image model never
  loads next to it.
- `manifest.json` records the hero video; placeholders and generated images are all WebP (alpha where needed).
- Example workflow "one prompt to website" now runs FLUX 3 Klein and LTX 2.5 through ComfyUI's own subgraphs; the
  LLM-only chain is now "quick draft (no images)".

### Phase 3: Ollama planning
- Nodes: SiteForge Ollama Config, SiteForge PRD Writer (`prd.json`, `prd.md`) and SiteForge Layout Planner
  (`plan.json`), with JSON-schema output, validation, 2 retries with the errors fed back, and `keep_alive: 0`.
- LLM nodes unload ComfyUI's models first; replies are capped at 16K tokens so a looping model fails fast.
- Plan: theme palettes must pass WCAG AA contrast; fonts come from a fixed list of open-licence families; image
  sizes follow role and aspect and are multiples of 16; UI text moved into `labels` for translated sites;
  a leading `#` on a section link target is accepted.
- The Layout Planner writes each image inline where a section uses it; code assigns ids and roles, trims to the
  image budget (portraits first) and repairs dead links, so local models no longer fail on cross-references.
- Section `type` is the first field, so schema-constrained output can pick any section kind.
- Example workflows in `example_workflows/`: one prompt to website, and build from plan without an LLM.

### Phase 2: ComfyUI nodes and preview
- Nodes: SiteForge Brief, SiteForge Site Builder (template mode, `plan_json` input) and SiteForge Preview & Export,
  passing a `SITEFORGE_PROJECT` dict.
- Routes `GET /siteforge/preview/{run_id}/{path}` and `GET /siteforge/zip/{run_id}`, confined to `output/siteforge/`.
- Live iframe preview in the Preview node with Open in browser and Download ZIP; the last run is restored when a
  workflow is reopened.
- Rebuilding into a run folder deletes images left over from an earlier plan.

### Phase 1: skeleton and builder, no LLM
- Pydantic schemas for `plan.json` and `manifest.json`, with reference checks (images, link targets, section ids).
- `sci-fi-glass` template with every section type: layered hero parallax, starfield canvas, scroll reveal,
  animated counters, masonry gallery with keyboard lightbox, FAQ accordion, demo forms, reduced-motion support.
- Placeholder images in the theme palette at each slot's exact size (WebP, PNG with alpha for foreground layers).
- Static site checks and `python -m siteforge.cli build` producing a run folder and ZIP.
