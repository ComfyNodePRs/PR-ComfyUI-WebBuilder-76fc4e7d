/* SiteForge runtime, shared by every template. Plain JS plus the bundled Lenis and Swiper; works from file://. */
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

  // Demo forms: no backend in v1, so confirm locally.
  document.querySelectorAll("[data-demo-form]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      form.querySelector(".form__status").textContent = form.dataset.demoForm;
      form.reset();
    });
  });

  // Starfield canvas: three depth layers that drift with scroll and twinkle.
  var canvas = document.querySelector(".starfield");
  if (canvas && canvas.getContext) {
    var ctx = canvas.getContext("2d");
    var stars = [];
    var w = 0;
    var h = 0;
    var starColor = "#ffffff";
    var readStarColor = function () { starColor = getComputedStyle(root).getPropertyValue("--text").trim() || starColor; };
    readStarColor();
    document.addEventListener("siteforge:mode", function () {
      readStarColor();
      if (reduceMotion) draw(0);
    });

    function seed() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var count = Math.min(420, Math.round((w * h) / 4500));
      stars = [];
      for (var i = 0; i < count; i++) {
        var depth = [0.02, 0.06, 0.12][i % 3];
        stars.push({ x: Math.random() * w, y: Math.random() * h, r: depth * 9 + Math.random() * 0.5, depth: depth, phase: Math.random() * 6.28 });
      }
    }

    function draw(t) {
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = starColor;
      var scroll = window.scrollY * motionScale;
      for (var i = 0; i < stars.length; i++) {
        var s = stars[i];
        var y = (s.y - scroll * s.depth) % h;
        if (y < 0) y += h;
        ctx.globalAlpha = reduceMotion ? 0.6 : 0.35 + 0.45 * (0.5 + 0.5 * Math.sin(t / 900 + s.phase));
        ctx.beginPath();
        ctx.arc(s.x, y, s.r, 0, 6.2832);
        ctx.fill();
      }
      if (!reduceMotion) window.requestAnimationFrame(draw);
    }

    seed();
    window.addEventListener("resize", function () {
      seed();
      if (reduceMotion) draw(0);
    });
    if (reduceMotion) draw(0);
    else window.requestAnimationFrame(draw);
  }
})();
