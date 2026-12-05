// SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
// The References node's grid: drop or browse pictures and videos, drag to reorder, x to remove. The order lives in the
// node's hidden `files` widget (a JSON list of paths in ComfyUI's input folder); the grid itself is never saved.
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const CSS = `
.siteforge-refs { display: flex; flex-direction: column; gap: 6px; width: 100%; height: 100%; box-sizing: border-box; font-size: 12px; }
.siteforge-refs__grid { flex: 1; min-height: 0; overflow-y: auto; display: grid; grid-template-columns: repeat(auto-fill, minmax(88px, 1fr));
  gap: 6px; align-content: start; padding: 6px; border: 1px dashed var(--border-color, #555); border-radius: 6px; }
.siteforge-refs.is-over .siteforge-refs__grid { border-color: #4a9eff; background: rgba(74, 158, 255, .08); }
.siteforge-refs__grid p { grid-column: 1 / -1; margin: 0; padding: 18px 6px; text-align: center; color: var(--descrip-text, #999); }
.siteforge-refs__tile { position: relative; aspect-ratio: 1; border-radius: 6px; overflow: hidden; cursor: grab; background: #111;
  outline: 1px solid var(--border-color, #444); }
.siteforge-refs__tile.is-dragging { opacity: .35; }
.siteforge-refs__tile.is-target { outline: 2px solid #4a9eff; }
.siteforge-refs__tile :is(img, video) { width: 100%; height: 100%; object-fit: cover; pointer-events: none; }
.siteforge-refs__tag { position: absolute; left: 4px; bottom: 4px; padding: 1px 5px; border-radius: 4px; background: rgba(0, 0, 0, .7); color: #fff; font: 600 11px/1.4 monospace; }
.siteforge-refs__del { position: absolute; top: 3px; right: 3px; width: 20px; height: 20px; padding: 0; border: 0; border-radius: 50%;
  background: rgba(0, 0, 0, .7); color: #fff; font-size: 14px; line-height: 20px; cursor: pointer; }
.siteforge-refs__del:hover { background: #d33; }
.siteforge-refs__bar { display: flex; gap: 6px; align-items: center; }
.siteforge-refs__bar button { padding: 5px 10px; border-radius: 6px; cursor: pointer; border: 1px solid var(--border-color, #444);
  background: var(--comfy-input-bg, #222); color: var(--input-text, #ddd); font: inherit; }
.siteforge-refs__bar span { color: var(--descrip-text, #999); }
`;

const VIDEO = /\.(mp4|webm|mov|mkv)$/i;
const ACCEPT = "image/png,image/jpeg,image/webp,video/mp4,video/webm,video/quicktime,video/x-matroska,.mkv";

function viewUrl(path) {
    const cut = path.lastIndexOf("/");
    const params = new URLSearchParams({ filename: path.slice(cut + 1), subfolder: path.slice(0, Math.max(cut, 0)), type: "input" });
    return api.apiURL(`/view?${params}`);
}

async function upload(file) {
    const body = new FormData();
    body.append("image", file);
    body.append("subfolder", "siteforge");
    body.append("type", "input");
    const res = await api.fetchApi("/upload/image", { method: "POST", body });
    if (!res.ok) throw new Error(`${file.name}: upload failed (${res.status})`);
    const { name, subfolder } = await res.json();
    return subfolder ? `${subfolder}/${name}` : name;
}

function buildGrid(node, filesWidget) {
    const root = document.createElement("div");
    root.className = "siteforge-refs";
    root.innerHTML = `
        <div class="siteforge-refs__grid"></div>
        <div class="siteforge-refs__bar">
            <button type="button">Browse...</button>
            <span>Drop pictures or videos; drag to reorder.</span>
            <input type="file" multiple hidden accept="${ACCEPT}">
        </div>`;
    const grid = root.querySelector(".siteforge-refs__grid");
    const input = root.querySelector("input");
    const status = root.querySelector(".siteforge-refs__bar span");
    let dragFrom = -1;

    const read = () => {
        try {
            const list = JSON.parse(filesWidget.value || "[]");
            return Array.isArray(list) ? list : [];
        } catch {
            return [];
        }
    };
    const write = (list) => {
        filesWidget.value = JSON.stringify(list);
        filesWidget.callback?.(filesWidget.value);
        node.setDirtyCanvas(true, true);
        render();
    };

    function render() {
        const list = read();
        const counts = { image: 0, video: 0 };
        grid.replaceChildren();
        if (!list.length) {
            grid.innerHTML = "<p>Drop pictures and videos here.<br>The prompt names them @image1 ... and @video1 ...</p>";
            return;
        }
        list.forEach((path, i) => {
            const kind = VIDEO.test(path) ? "video" : "image";
            counts[kind] += 1;
            const tile = document.createElement("div");
            tile.className = "siteforge-refs__tile";
            tile.draggable = true;
            tile.title = path.split("/").pop();
            const media = document.createElement(kind === "video" ? "video" : "img");
            media.src = viewUrl(path);
            if (kind === "video") Object.assign(media, { muted: true, preload: "metadata" });
            const tag = document.createElement("span");
            tag.className = "siteforge-refs__tag";
            tag.textContent = `@${kind}${counts[kind]}`;
            const del = document.createElement("button");
            del.type = "button";
            del.className = "siteforge-refs__del";
            del.textContent = "×";
            del.title = "Remove";
            del.addEventListener("click", () => write(read().filter((_, j) => j !== i)));
            tile.append(media, tag, del);
            tile.addEventListener("dragstart", (e) => {
                dragFrom = i;
                e.dataTransfer.effectAllowed = "move";
                e.dataTransfer.setData("text/plain", tile.title);
                tile.classList.add("is-dragging");
            });
            tile.addEventListener("dragend", () => {
                dragFrom = -1;
                tile.classList.remove("is-dragging");
            });
            tile.addEventListener("dragover", (e) => {
                if (dragFrom < 0) return;
                e.preventDefault();
                tile.classList.add("is-target");
            });
            tile.addEventListener("dragleave", () => tile.classList.remove("is-target"));
            tile.addEventListener("drop", (e) => {
                if (dragFrom < 0) return;
                e.preventDefault();
                e.stopPropagation();
                const moved = read();
                moved.splice(i, 0, ...moved.splice(dragFrom, 1));
                write(moved);
            });
            grid.append(tile);
        });
    }

    async function add(files) {
        const picked = [...files].filter((f) => f.type.startsWith("image/") || f.type.startsWith("video/") || VIDEO.test(f.name));
        for (const [n, file] of picked.entries()) {
            status.textContent = `Uploading ${n + 1} of ${picked.length}...`;
            try {
                write([...read(), await upload(file)]);
            } catch (err) {
                status.textContent = err.message;
                return;
            }
        }
        status.textContent = "Drop pictures or videos; drag to reorder.";
    }

    // files from the desktop; stopped here so ComfyUI does not open them as a workflow or a Load Image node
    root.addEventListener("dragover", (e) => {
        if (dragFrom >= 0 || !e.dataTransfer.types.includes("Files")) return;
        e.preventDefault();
        e.stopPropagation();
        root.classList.add("is-over");
    });
    root.addEventListener("dragleave", (e) => {
        if (!root.contains(e.relatedTarget)) root.classList.remove("is-over");
    });
    root.addEventListener("drop", (e) => {
        root.classList.remove("is-over");
        if (dragFrom >= 0 || !e.dataTransfer.files.length) return;
        e.preventDefault();
        e.stopPropagation();
        add(e.dataTransfer.files);
    });
    root.querySelector("button").addEventListener("click", () => input.click());
    input.addEventListener("change", () => {
        add(input.files);
        input.value = "";
    });

    // Presentation only: an own `serialize = false` keeps it out of widgets_values (the option alone is ignored).
    const widget = node.addDOMWidget("siteforge_references", "siteforge_references", root, {
        serialize: false,
        getMinHeight: () => 200,
        getValue: () => "",
        setValue: () => {},
    });
    widget.serialize = false;
    render();
    return render;
}

app.registerExtension({
    name: "SiteForge.References",
    setup() {
        const style = document.createElement("style");
        style.textContent = CSS;
        document.head.append(style);
    },
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "SiteForgeReferences") return;

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            onNodeCreated?.apply(this, arguments);
            const files = this.widgets.find((w) => w.name === "files");
            files.hidden = true;
            this.siteforgeRender = buildGrid(this, files);
            this.setSize([Math.max(this.size[0], 420), Math.max(this.size[1], 320)]);
        };

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            onConfigure?.apply(this, arguments);
            this.siteforgeRender?.();
        };
    },
});
