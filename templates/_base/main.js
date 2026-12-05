/* SiteForge runtime by Geekatplay Studio - Vladimir Chopine, geekatplay.com. Shared by every template. Plain JS plus the bundled Lenis and Swiper; works from file://. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var motionScale = { low: 0.4, medium: 0.7, high: 1 }[document.body.dataset.motion] || 1;
  var lang = document.documentElement.lang || "en";

  if (reduceMotion) {
    document.querySelectorAll("video[autoplay]").forEach(function (v) { v.pause(); v.currentTime = 0; });
  }

  // Header: shrink on scroll, mobile menu, active link.
  var header = document.querySelector(".site-header");
  var toggle = document.querySelector(".nav-toggle");
  var menu = document.getElementById("nav-menu");

  // Light and dark mode: the head script already chose one; the button switches and remembers it.
  var root = document.documentElement;
  var modeButton = document.querySelector(".mode-toggle");
  function setMode(mode, remember) {
    root.classList.add("mode-switching");
    root.dataset.theme = mode;
    if (remember) {
      try { localStorage.setItem("siteforge-theme", mode); } catch (e) {}
    }
    if (modeButton) modeButton.setAttribute("aria-pressed", String(mode === "dark"));
    document.dispatchEvent(new CustomEvent("siteforge:mode"));
    window.setTimeout(function () { root.classList.remove("mode-switching"); }, 500);
  }
  if (modeButton) {
    modeButton.setAttribute("aria-pressed", String(root.dataset.theme === "dark"));
    modeButton.addEventListener("click", function () { setMode(root.dataset.theme === "dark" ? "light" : "dark", true); });
  }
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (e) {
    var saved = null;
    try { saved = localStorage.getItem("siteforge-theme"); } catch (err) {}
    if (!saved && document.body.dataset.start === "system") setMode(e.matches ? "dark" : "light", false);
  });

  // Smooth scrolling (Lenis); anchor links stop below the fixed header. Off under reduced motion.
  if (!reduceMotion && window.Lenis) {
    new window.Lenis({ autoRaf: true, anchors: { offset: -header.offsetHeight - 16 } });
  }

  function setMenu(open) {
    toggle.setAttribute("aria-expanded", String(open));
    menu.classList.toggle("is-open", open);
  }

  if (toggle && menu) {
    toggle.addEventListener("click", function () {
      setMenu(toggle.getAttribute("aria-expanded") !== "true");
    });
    menu.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menu.classList.contains("is-open")) {
        setMenu(false);
        toggle.focus();
      }
    });
  }

  var navLinks = {};
  document.querySelectorAll(".site-nav__link[href^='#']").forEach(function (a) {
    navLinks[a.getAttribute("href").slice(1)] = a;
  });
  var spy = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      var link = navLinks[entry.target.id];
      if (!link || !entry.isIntersecting) return;
      Object.keys(navLinks).forEach(function (id) { navLinks[id].removeAttribute("aria-current"); });
      link.setAttribute("aria-current", "true");
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  Object.keys(navLinks).forEach(function (id) {
    var section = document.getElementById(id);
    if (section) spy.observe(section);
  });

  // Parallax: each [data-speed] element moves relative to its [data-parallax] box.
  // Boxes are never transformed themselves, so reading their rects stays stable.
  var layers = [];
  if (!reduceMotion) {
    document.querySelectorAll("[data-speed]").forEach(function (el) {
      layers.push({
        el: el,
        box: el.closest("[data-parallax]") || el.parentElement,
        speed: parseFloat(el.dataset.speed) * motionScale,
        fade: el.hasAttribute("data-fade")
      });
    });
  }

  var ticking = false;
  function frame() {
    ticking = false;
    var vh = window.innerHeight;
    header.classList.toggle("is-scrolled", window.scrollY > 40);

    var rects = layers.map(function (l) { return l.box.getBoundingClientRect(); });
    layers.forEach(function (l, i) {
      var r = rects[i];
      if (r.bottom < -vh * 0.25 || r.top > vh * 1.25) return;
      var offset = (vh / 2 - (r.top + r.height / 2)) * l.speed;
      l.el.style.transform = "translate3d(0," + offset.toFixed(1) + "px,0)";
      if (l.fade) l.el.style.opacity = Math.max(0, Math.min(1, 1 + r.top / (r.height * 0.6))).toFixed(3);
    });
  }
  function requestFrame() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(frame);
    }
  }
  window.addEventListener("scroll", requestFrame, { passive: true });
  window.addEventListener("resize", requestFrame);
  frame();

  // Scroll reveal and counters.
  var revealer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-visible");
      revealer.unobserve(entry.target);
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });
  document.querySelectorAll("[data-reveal]").forEach(function (el) { revealer.observe(el); });

  function runCounter(el) {
    var target = parseFloat(el.dataset.count);
    var decimals = parseInt(el.dataset.decimals, 10) || 0;
    var fmt = new Intl.NumberFormat(lang, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    var start = null;
    var duration = 1600;
    function step(t) {
      if (start === null) start = t;
      var p = Math.min(1, (t - start) / duration);
      el.textContent = fmt.format(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) window.requestAnimationFrame(step);
    }
    window.requestAnimationFrame(step);
  }
  if (!reduceMotion) {
    var counter = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        counter.unobserve(entry.target);
        runCounter(entry.target);
      });
    }, { threshold: 0.6 });
    document.querySelectorAll("[data-count]").forEach(function (el) { counter.observe(el); });
  }

  // Gallery lightbox, one per gallery section.
  document.querySelectorAll("[data-gallery]").forEach(function (section) {
    var dialog = section.querySelector(".lightbox");
    var big = dialog.querySelector(".lightbox__img");
    var caption = dialog.querySelector(".lightbox__caption");
    var thumbs = Array.prototype.slice.call(section.querySelectorAll(".gallery__img"));
    var index = 0;

    function show(i) {
      index = (i + thumbs.length) % thumbs.length;
      big.src = thumbs[index].currentSrc || thumbs[index].src;
      big.alt = thumbs[index].alt;
      caption.textContent = thumbs[index].alt;
    }

    section.querySelectorAll(".gallery__btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        show(parseInt(btn.dataset.index, 10));
        dialog.showModal();
      });
    });
    dialog.querySelector(".lightbox__close").addEventListener("click", function () { dialog.close(); });
    dialog.querySelector(".lightbox__prev").addEventListener("click", function () { show(index - 1); });
    dialog.querySelector(".lightbox__next").addEventListener("click", function () { show(index + 1); });
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) dialog.close();
    });
    dialog.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(index - 1);
      if (e.key === "ArrowRight") show(index + 1);
    });
  });

  // Video galleries: a click plays the clip large; closing the player stops it.
  document.querySelectorAll("[data-videos]").forEach(function (section) {
    var dialog = section.querySelector(".player");
    var player = dialog.querySelector(".player__video");
    var caption = dialog.querySelector(".lightbox__caption");
    section.querySelectorAll(".clip__btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        player.src = btn.dataset.video;
        caption.textContent = btn.dataset.title;
        caption.hidden = !btn.dataset.title;
        dialog.showModal();
        player.play().catch(function () {});
      });
    });
    dialog.querySelector(".lightbox__close").addEventListener("click", function () { dialog.close(); });
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", function () { player.pause(); });
  });

  // Slideshows (Swiper): cross-fade, autoplay unless reduced motion, keyboard and button control.
  if (window.Swiper) {
    document.querySelectorAll("[data-slideshow]").forEach(function (el) {
      new window.Swiper(el, {
        rewind: true,
        speed: 1400,
        effect: "fade",
        fadeEffect: { crossFade: true },
        autoplay: reduceMotion ? false : { delay: 5500, pauseOnMouseEnter: true },
        keyboard: { enabled: true, onlyInViewport: true },
        navigation: { prevEl: el.querySelector(".slideshow__prev"), nextEl: el.querySelector(".slideshow__next") },
        pagination: { el: el.querySelector(".slideshow__count"), type: "fraction" },
        a11y: { prevSlideMessage: el.dataset.prev, nextSlideMessage: el.dataset.next }
      });
    });
  }

  // Catalogue filters: a chip shows the items of its category, "all" every item.
  document.querySelectorAll("[data-catalogue]").forEach(function (section) {
    var chips = section.querySelectorAll("[data-filter]");
    var items = section.querySelectorAll("[data-tags]");
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var f = chip.dataset.filter;
        chips.forEach(function (c) { c.setAttribute("aria-pressed", String(c === chip)); });
        items.forEach(function (item) { item.hidden = f !== "all" && item.dataset.tags.split(" ").indexOf(f) < 0; });
      });
    });
  });

  // Swipeable rows ([data-scroller]): the buttons move the [data-track] one item, wrapping round at the ends.
  document.querySelectorAll("[data-scroller]").forEach(function (box) {
    var track = box.querySelector("[data-track]");
    box.querySelectorAll("[data-step]").forEach(function (button) {
      button.addEventListener("click", function () {
        var dir = Number(button.dataset.step);
        var first = track.firstElementChild;
        var step = first ? first.getBoundingClientRect().width + (parseFloat(getComputedStyle(first).marginRight) || 0) + (parseFloat(getComputedStyle(track).columnGap) || 0) : track.clientWidth;
        var behavior = reduceMotion ? "auto" : "smooth";
        if (dir > 0 && track.scrollLeft + track.clientWidth >= track.scrollWidth - 2) track.scrollTo({ left: 0, behavior: behavior });
        else if (dir < 0 && track.scrollLeft <= 2) track.scrollTo({ left: track.scrollWidth, behavior: behavior });
        else track.scrollBy({ left: step * dir, behavior: behavior });
      });
    });
  });

  // Demo forms: no backend in v1, so confirm locally.
  document.querySelectorAll("[data-demo-form]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      form.querySelector(".form__status").textContent = form.dataset.demoForm;
      form.reset();
    });
  });

  // Page effects, picked per site on <body>: data-bg, data-cursor, data-images and data-text. Under reduced motion
  // only a still frame of the stars or waves background is drawn.
  var body = document.body;
  var fx = { bg: body.dataset.bg || "none", cursor: body.dataset.cursor || "none", images: body.dataset.images, text: body.dataset.text };
  var fine = !reduceMotion && window.matchMedia("(pointer: fine)").matches;
  var colors = {};
  function readColors() {
    var style = getComputedStyle(root);
    ["text", "primary", "accent"].forEach(function (k) { colors[k] = style.getPropertyValue("--" + k).trim(); });
    colors.snow = root.dataset.theme === "dark" ? colors.text : colors.primary;
  }
  readColors();

  // Particles: size and speed ranges in px and px per frame (negative speed rises), colours from the palette.
  var KINDS = {
    petals: { n: 28, size: [5, 9], vy: [0.5, 1.1], color: ["primary", "accent"], shape: "petal", alpha: 0.75 },
    leaves: { n: 18, size: [8, 13], vy: [0.6, 1.2], color: ["accent", "primary"], shape: "leaf", alpha: 0.7 },
    snow: { n: 90, size: [1.2, 3.4], vy: [0.35, 1.1], color: ["snow"], shape: "dot", alpha: 0.7 },
    embers: { n: 45, size: [1, 2.6], vy: [-1.4, -0.5], color: ["accent", "primary"], shape: "glow", alpha: 0.9, pulse: 180 },
    bubbles: { n: 24, size: [4, 15], vy: [-1, -0.35], color: ["primary", "accent"], shape: "bubble", alpha: 0.5 },
    fireflies: { n: 30, size: [1.4, 2.8], vy: [0, 0], color: ["accent"], shape: "glow", alpha: 0.9, pulse: 500, wander: true }
  };
  var SPARK = { size: [1.5, 3], vy: [-0.3, 0.6], color: ["primary", "accent"], shape: "glow", alpha: 0.9 };
  var kind = reduceMotion ? null : KINDS[fx.bg];
  var trailKind = fine && fx.cursor === "trail" ? kind || SPARK : null;

  function rand(range) { return range[0] + Math.random() * (range[1] - range[0]); }
  function particle(k, x, y) {
    return { k: k, x: x, y: y, size: rand(k.size), vy: rand(k.vy), vx: (Math.random() - 0.5) * 0.6, rot: Math.random() * 6.28,
             spin: (Math.random() - 0.5) * 0.04, phase: Math.random() * 6.28, depth: 0.4 + Math.random() * 0.6, life: 1,
             color: k.color[Math.floor(Math.random() * k.color.length)] };
  }

  function layer(cls) {
    var c = document.createElement("canvas");
    c.className = "fx " + cls;
    c.setAttribute("aria-hidden", "true");
    body.appendChild(c);
    return c.getContext("2d");
  }
  var back = fx.bg === "stars" || fx.bg === "waves" ? layer("fx--back") : null;
  var front = kind || trailKind ? layer("fx--front") : null;

  var pointer = null;
  var followers = [];
  if (fine && (fx.cursor === "glow" || fx.cursor === "ring")) {
    (fx.cursor === "glow" ? ["fx-glow"] : ["fx-ring", "fx-dot"]).forEach(function (cls) {
      var el = document.createElement("div");
      el.className = cls;
      el.setAttribute("aria-hidden", "true");
      body.appendChild(el);
      followers.push({ el: el, x: 0, y: 0, ease: { "fx-glow": 0.1, "fx-ring": 0.22, "fx-dot": 1 }[cls] });
    });
    document.addEventListener("pointerover", function (e) {
      body.classList.toggle("fx-over-link", !!e.target.closest("a, button, summary, input, textarea, select, label"));
    });
  }

  var w = 0;
  var h = 0;
  var stars = [];
  var particles = [];
  var trail = [];
  function fit(ctx) {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    ctx.canvas.width = Math.round(w * dpr);
    ctx.canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function resize() {
    w = window.innerWidth;
    h = window.innerHeight;
    if (back) fit(back);
    if (front) fit(front);
    if (fx.bg === "stars") {
      stars = [];
      for (var i = 0, n = Math.min(420, Math.round((w * h) / 4500)); i < n; i++) {
        var depth = [0.02, 0.06, 0.12][i % 3];
        stars.push({ x: Math.random() * w, y: Math.random() * h, r: depth * 9 + Math.random() * 0.5, depth: depth, phase: Math.random() * 6.28 });
      }
    }
    if (kind && !particles.length) {
      for (var j = 0, count = Math.round(kind.n * motionScale * Math.min(1.3, Math.max(0.5, w / 1400))); j < count; j++) {
        particles.push(particle(kind, Math.random() * w, Math.random() * h));
      }
    }
    if (reduceMotion && back) drawBack(0);
  }

  function drawBack(t) {
    back.clearRect(0, 0, w, h);
    var scroll = window.scrollY * motionScale;
    if (fx.bg === "stars") {
      // three depth layers that drift with scroll and twinkle
      back.fillStyle = colors.text;
      stars.forEach(function (s) {
        var y = (s.y - scroll * s.depth) % h;
        if (y < 0) y += h;
        back.globalAlpha = reduceMotion ? 0.6 : 0.35 + 0.45 * (0.5 + 0.5 * Math.sin(t / 900 + s.phase));
        back.beginPath();
        back.arc(s.x, y, s.r, 0, 6.2832);
        back.fill();
      });
      return;
    }
    // waves: three swells along the bottom of the window, moving with time and scroll
    for (var i = 0; i < 3; i++) {
      var base = h * (0.74 + i * 0.08);
      back.beginPath();
      back.moveTo(0, h);
      for (var x = 0; x <= w + 24; x += 24) {
        back.lineTo(x, base + Math.sin(x * (0.004 - i * 0.0008) + t / (5200 + i * 1800) + i * 1.7 + scroll * 0.002) * (18 + i * 8));
      }
      back.lineTo(w, h);
      back.closePath();
      back.globalAlpha = 0.07 + i * 0.03;
      back.fillStyle = i % 2 ? colors.accent : colors.primary;
      back.fill();
    }
  }

  function move(p, dt, t, scrolled, loose) {
    if (p.k.wander) {
      p.rot += (Math.random() - 0.5) * 0.3;
      p.x += Math.cos(p.rot) * 0.5 * dt;
      p.y += Math.sin(p.rot) * 0.5 * dt;
    } else {
      p.y += p.vy * dt;
      p.x += (p.vx + Math.sin(t / 1400 + p.phase) * 0.5) * dt;
      p.rot += p.spin * dt;
    }
    if (loose) return;
    p.y -= scrolled * 0.25 * p.depth;
    if (pointer) {
      // particles drift out of the pointer's way
      var dx = p.x - pointer.x;
      var dy = p.y - pointer.y;
      var d = Math.sqrt(dx * dx + dy * dy);
      if (d > 1 && d < 100) {
        p.x += (dx / d) * (1 - d / 100) * 2 * dt;
        p.y += (dy / d) * (1 - d / 100) * 2 * dt;
      }
    }
    if (p.y > h + 30) { p.y = -30; p.x = Math.random() * w; }
    else if (p.y < -30) { p.y = h + 30; p.x = Math.random() * w; }
    if (p.x > w + 30) p.x = -30;
    else if (p.x < -30) p.x = w + 30;
  }

  function drawParticle(ctx, p, t) {
    var s = p.size;
    var c = colors[p.color];
    ctx.save();
    ctx.translate(p.x, p.y);
    ctx.globalAlpha = p.k.alpha * p.life * (p.k.pulse ? 0.55 + 0.45 * Math.sin(t / p.k.pulse + p.phase) : 1);
    ctx.fillStyle = c;
    ctx.strokeStyle = c;
    ctx.beginPath();
    if (p.k.shape === "petal" || p.k.shape === "leaf") {
      ctx.rotate(p.rot);
      ctx.scale(1, 0.25 + 0.75 * Math.abs(Math.cos(p.phase + t / 900)));  // a slow flutter as it turns
      if (p.k.shape === "petal") {
        // a cherry blossom petal: rounded, with a notch at the tip
        ctx.moveTo(0, -s * 0.6);
        ctx.quadraticCurveTo(s * 0.35, -s * 1.05, s * 0.75, -s * 0.45);
        ctx.quadraticCurveTo(s * 0.7, s * 0.6, 0, s);
        ctx.quadraticCurveTo(-s * 0.7, s * 0.6, -s * 0.75, -s * 0.45);
        ctx.quadraticCurveTo(-s * 0.35, -s * 1.05, 0, -s * 0.6);
      } else {
        ctx.moveTo(0, -s);
        ctx.quadraticCurveTo(s * 0.75, 0, 0, s);
        ctx.quadraticCurveTo(-s * 0.75, 0, 0, -s);
      }
      ctx.fill();
    } else if (p.k.shape === "bubble") {
      ctx.lineWidth = 1.2;
      ctx.arc(0, 0, s, 0, 6.2832);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(-s * 0.35, -s * 0.35, s * 0.2, 0, 6.2832);
      ctx.fill();
    } else {
      if (p.k.shape === "glow") {
        ctx.shadowBlur = s * 6;
        ctx.shadowColor = c;
      }
      ctx.arc(0, 0, s, 0, 6.2832);
      ctx.fill();
    }
    ctx.restore();
  }

  if (fine) {
    window.addEventListener("pointermove", function (e) {
      if (!pointer) followers.forEach(function (f) { f.x = e.clientX; f.y = e.clientY; });
      pointer = { x: e.clientX, y: e.clientY };
      body.classList.add("fx-pointer");
      if (trailKind && trail.length < 80 && Math.random() < 0.5) {
        trail.push(particle(trailKind, pointer.x + (Math.random() - 0.5) * 10, pointer.y + (Math.random() - 0.5) * 10));
      }
    }, { passive: true });
    root.addEventListener("mouseleave", function () {
      pointer = null;
      body.classList.remove("fx-pointer");
    });
  }

  var lastT = 0;
  var lastY = window.scrollY;
  function tick(t) {
    var dt = lastT ? Math.min(3, (t - lastT) / 16.7) : 1;
    var scrolled = window.scrollY - lastY;
    lastT = t;
    lastY = window.scrollY;
    if (back) drawBack(t);
    if (front) {
      front.clearRect(0, 0, w, h);
      particles.forEach(function (p) { move(p, dt, t, scrolled); drawParticle(front, p, t); });
      trail = trail.filter(function (p) { p.life -= 0.022 * dt; return p.life > 0; });
      trail.forEach(function (p) { move(p, dt * 0.6, t, 0, true); drawParticle(front, p, t); });
    }
    if (pointer) {
      followers.forEach(function (f) {
        f.x += (pointer.x - f.x) * f.ease;
        f.y += (pointer.y - f.y) * f.ease;
        f.el.style.transform = "translate3d(" + f.x.toFixed(1) + "px," + f.y.toFixed(1) + "px,0)";
      });
    }
    window.requestAnimationFrame(tick);
  }

  if (back || front) {
    resize();
    window.addEventListener("resize", resize);
  }
  if (!reduceMotion && (back || front || followers.length)) window.requestAnimationFrame(tick);
  document.addEventListener("siteforge:mode", function () {
    readColors();
    if (reduceMotion && back) drawBack(0);
  });

  // Buttons lean towards the pointer; the offset is taken back out so the button does not chase itself.
  if (fine && fx.cursor === "magnetic") {
    document.querySelectorAll(".btn, .mode-toggle, .site-nav__link").forEach(function (el) {
      var off = [0, 0];
      el.addEventListener("pointermove", function (e) {
        var r = el.getBoundingClientRect();
        off = [(e.clientX - (r.left - off[0] + r.width / 2)) * 0.3, (e.clientY - (r.top - off[1] + r.height / 2)) * 0.4];
        el.style.transform = "translate(" + off[0].toFixed(1) + "px," + off[1].toFixed(1) + "px)";
      });
      el.addEventListener("pointerleave", function () {
        off = [0, 0];
        el.style.transform = "";
      });
    });
  }

  // Pictures lean in 3D towards the pointer.
  if (fine && fx.images === "tilt") {
    document.querySelectorAll(".card, .frame, .gallery__btn").forEach(function (el) {
      el.addEventListener("pointermove", function (e) {
        var r = el.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - 0.5;
        var y = (e.clientY - r.top) / r.height - 0.5;
        el.classList.add("is-tilting");
        el.style.transform = "perspective(900px) rotateX(" + (-y * 8).toFixed(2) + "deg) rotateY(" + (x * 10).toFixed(2) + "deg) scale(1.02)";
      });
      el.addEventListener("pointerleave", function () { el.style.transform = ""; });
    });
  }

  // Headline effects start when the headline comes into view.
  function scramble(el) {
    var text = el.textContent;
    var glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=<>/";
    var duration = 500 + text.length * 30;
    var start = null;
    el.setAttribute("aria-label", text);
    function step(t) {
      if (start === null) start = t;
      var done = Math.min(1, (t - start) / duration) * text.length;
      var out = "";
      for (var i = 0; i < text.length; i++) {
        out += i < done || /\s/.test(text[i]) ? text[i] : glyphs[Math.floor(Math.random() * glyphs.length)];
      }
      el.textContent = out;
      if (done < text.length) window.requestAnimationFrame(step);
      else el.removeAttribute("aria-label");
    }
    window.requestAnimationFrame(step);
  }

  if (!reduceMotion && fx.text && fx.text !== "rise") {
    // word by word: Intl.Segmenter also finds the words of Chinese and Japanese; punctuation stays with its word
    var segmenter = window.Intl && Intl.Segmenter ? new Intl.Segmenter(lang, { granularity: "word" }) : null;
    var heads = document.querySelectorAll(".hero__title, .section-title, .cta__title");
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        seen.unobserve(entry.target);
        entry.target.classList.add("is-on");
        if (fx.text === "scramble") scramble(entry.target);
      });
    }, { threshold: 0.4 });
    heads.forEach(function (el) {
      el.classList.add("fx-text");
      if (fx.text === "split") {
        var parts = segmenter ? Array.from(segmenter.segment(el.textContent)) : el.textContent.split(/(\s+)/).map(function (s) { return { segment: s, isWordLike: true }; });
        var word = null;
        var i = 0;
        el.textContent = "";
        parts.forEach(function (part) {
          if (!part.segment.trim()) {
            el.appendChild(document.createTextNode(part.segment));
            word = null;
          } else if (word && !part.isWordLike) {
            word.textContent += part.segment;
          } else {
            word = document.createElement("span");
            word.className = "fx-w";
            word.style.setProperty("--i", i++);
            word.textContent = part.segment;
            el.appendChild(word);
          }
        });
      }
      seen.observe(el);
    });
  }
})();
