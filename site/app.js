// Bipul's site: nav, typed text, counters, tilt, timeline, 3D laptop. No dependencies, no network.
// Smoothness rules: animate only transform/opacity, batch work in requestAnimationFrame,
// never read layout inside pointer/scroll events, and pause what isn't on screen.
(() => {
  "use strict";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = matchMedia("(pointer: fine)").matches;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  // ---- floating nav: shows after the hero, highlights the section in view
  const nav = $(".site-nav"), hero = $(".hero");
  const links = new Map($$(".site-nav a").map(a => [a.getAttribute("href").slice(1), a]));
  new IntersectionObserver(([e]) => {
    nav.classList.toggle("on", !e.isIntersecting);
    hero.classList.toggle("off", !e.isIntersecting); // pause hero animations off-screen
  }, { threshold: 0.05 }).observe(hero);
  const spy = new IntersectionObserver(es => {
    for (const e of es) if (e.isIntersecting) {
      links.forEach(a => a.classList.remove("active"));
      const a = links.get(e.target.id);
      if (a) { a.classList.add("active"); const ul = a.closest("ul"); ul.scrollTo({ left: a.offsetLeft - (ul.clientWidth - a.offsetWidth) / 2, behavior: reduce ? "auto" : "smooth" }); }
    }
  }, { rootMargin: "-45% 0px -50% 0px" });
  links.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });

  // ---- idle: ambient animations rest after 7 s without input and resume exactly where they stopped
  const root = document.documentElement;
  let idleT = 0;
  const wake = () => {
    if (root.classList.contains("idle")) root.classList.remove("idle");
    clearTimeout(idleT);
    idleT = setTimeout(() => root.classList.add("idle"), 7000);
  };
  ["pointermove", "pointerdown", "scroll", "keydown", "touchstart", "wheel"].forEach(ev => addEventListener(ev, wake, { passive: true }));
  wake();

  // ---- boot log: a short kernel boot plays over the page on load; any key, click or scroll skips it
  const bootEl = $("#boot");
  const BOOT_SKIP = ["keydown", "pointerdown", "wheel", "touchstart"];
  let booted = false;
  const bootWaiters = [];
  const afterBoot = fn => { if (booted) fn(); else bootWaiters.push(fn); };
  const endBoot = () => {
    if (booted) return;
    booted = true;
    BOOT_SKIP.forEach(ev => removeEventListener(ev, endBoot));
    root.classList.remove("booting");
    if (bootEl) { bootEl.classList.add("out"); setTimeout(() => bootEl.remove(), 900); }
    bootWaiters.splice(0).forEach(fn => fn());
  };
  if (reduce || !bootEl || location.hash.length > 1 || scrollY > 40) endBoot();   // deep links and reloads mid-page skip it
  else {
    BOOT_SKIP.forEach(ev => addEventListener(ev, endBoot, { passive: true }));
    const LOG = [
      ["t", "[    0.000000] ", "", "Linux version 7.3.8-cachyos (words@free) #1 SMP PREEMPT_DYNAMIC"],
      ["t", "[    0.000412] ", "", "Command line: quiet splash curiosity=max trackers=0"],
      ["t", "[    0.081337] ", "", "CPU0: AMD Ryzen 5 7520U, 8 threads of daydreaming"],
      ["t", "[    0.142006] ", "", "Memory: 16G available, 0K reserved for ads"],
      ["t", "[    0.230118] ", "hl", "mt7920: firmware loaded, scanning… 12 networks found"],
      ["t", "[    0.318004] ", "", "btrfs: mounted /home/bipul/literature (ro, timeless)"],
      ["t", "[    0.402771] ", "", "btrfs: mounted /home/bipul/linux (rw, curious)"],
      ["ok", "[  OK  ] ", "", "Reached target Free Software."],
      ["ok", "[  OK  ] ", "", "Started Hyprland compositor."],
      ["ok", "[  OK  ] ", "", "Started portfolio.service: words are free."],
      ["", "", "vi", "\nArch Linux 7.3.8-cachyos (tty1)\n\nideapad login: bipul (automatic)"],
    ];
    const log = $("#bootlog");
    let i = 0;
    const step = () => {
      if (booted) return;
      if (i >= LOG.length) { setTimeout(endBoot, 450); return; }
      const [pc, pre, mc, msg] = LOG[i++];
      if (pre) { const s = document.createElement("span"); s.className = pc; s.textContent = pre; log.append(s); }
      const m = document.createElement("span"); if (mc) m.className = mc; m.textContent = msg + "\n"; log.append(m);
      setTimeout(step, 40 + Math.random() * 70);
    };
    setTimeout(step, 200);
  }

  // ---- the name in particles: dots drift in from lines of "text", settle into "Bipul", and scatter from the cursor
  const inkCv = $("#ink"), h1 = $(".hero h1");
  if (inkCv && h1 && !reduce && inkCv.getContext && window.Path2D) {
    const ctx = inkCv.getContext("2d");
    const STRIDE = 7, NB = 12;
    // the same gradient the heading uses: white → cyan → violet → blue
    const STOPS = [[0, [255, 255, 255]], [0.4, [3, 177, 252]], [0.78, [168, 85, 247]], [1, [0, 122, 255]]];
    const COLORS = Array.from({ length: NB }, (_, i) => {
      const t = i / (NB - 1);
      let j = 0; while (j < STOPS.length - 2 && t > STOPS[j + 1][0]) j++;
      const [a, ca] = STOPS[j], [b, cb] = STOPS[j + 1], k = (t - a) / (b - a);
      return "rgb(" + ca.map((v, n) => Math.round(v + (cb[n] - v) * k)).join(",") + ")";
    });
    let W = 0, H = 0, P = null, B = null, n = 0, size = 2, t0 = 0, armed = false, running = false, visible = true, built = false;
    const mouse = { x: -1e4, y: -1e4, on: false };

    const build = () => {
      W = hero.clientWidth; H = hero.clientHeight;
      if (!W || !H) return;
      const dpr = Math.min(devicePixelRatio || 1, 2);
      inkCv.width = Math.round(W * dpr); inkCv.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      // where the real heading sits (offsets ignore its entrance animation)
      let x = 0, y = 0;
      for (let e = h1; e && e !== hero; e = e.offsetParent) { x += e.offsetLeft; y += e.offsetTop; }
      const cs = getComputedStyle(h1), fs = parseFloat(cs.fontSize);
      const bw = h1.offsetWidth, bh = h1.offsetHeight;
      const off = document.createElement("canvas"); off.width = bw; off.height = bh;
      const o = off.getContext("2d");
      o.font = `700 ${fs}px Poppins, system-ui, sans-serif`;
      if ("letterSpacing" in o) o.letterSpacing = (fs * -0.03).toFixed(2) + "px";
      o.textAlign = "center"; o.fillStyle = "#fff";
      const word = h1.textContent.trim(), m = o.measureText(word);
      const padT = parseFloat(cs.paddingTop), lineH = bh - padT - parseFloat(cs.paddingBottom);
      if (m.fontBoundingBoxAscent) {
        o.textBaseline = "alphabetic";
        o.fillText(word, bw / 2, padT + (lineH - (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent)) / 2 + m.fontBoundingBoxAscent);
      } else { o.textBaseline = "middle"; o.fillText(word, bw / 2, bh / 2); }
      const gap = Math.max(2, Math.round(fs / 42));
      const data = o.getImageData(0, 0, bw, bh).data, pts = [];
      let minX = 1e9, maxX = -1e9;
      for (let yy = 0; yy < bh; yy += gap) for (let xx = 0; xx < bw; xx += gap)
        if (data[(yy * bw + xx) * 4 + 3] > 128) { pts.push(x + xx, y + yy); minX = Math.min(minX, xx); maxX = Math.max(maxX, xx); }
      n = pts.length / 2;
      if (!n) return;
      minX += x; maxX += x;
      const span = Math.max(1, maxX - minX), lh = Math.max(12, gap * 5);
      P = new Float32Array(n * STRIDE); B = new Uint8Array(n);
      for (let i = 0; i < n; i++) {
        const k = i * STRIDE, tx = pts[i * 2];
        P[k] = 30 + Math.random() * (W - 60);                                         // start: scattered along lines,
        P[k + 1] = Math.floor(Math.random() * (H / lh)) * lh + lh / 2;               // like a page of text
        P[k + 2] = P[k + 3] = 0;
        P[k + 4] = tx; P[k + 5] = pts[i * 2 + 1];
        P[k + 6] = ((tx - minX) / span) * 700 + Math.random() * 450;                 // letters gather left to right
        B[i] = Math.min(NB - 1, Math.round(((tx - minX) / span) * (NB - 1)));
      }
      size = Math.max(1.3, gap * (fs < 90 ? 0.8 : 0.62));            // small screens: fuller dots
      built = true;
      hero.classList.add("inked");
      if (armed) t0 = performance.now() - 3000;                                       // rebuilt after a resize: settle at once
      start();
    };
    const frame = now => {
      if (!running) return;
      const el = armed ? now - t0 : -1;
      ctx.clearRect(0, 0, W, H);
      const R = Math.min(130, W * 0.14), R2 = R * R, paths = COLORS.map(() => new Path2D());
      let energy = 0;
      for (let i = 0; i < n; i++) {
        const k = i * STRIDE;
        let x = P[k], y = P[k + 1], vx = P[k + 2], vy = P[k + 3];
        if (el > P[k + 6]) { vx += (P[k + 4] - x) * 0.018; vy += (P[k + 5] - y) * 0.018; }
        if (mouse.on) {
          const dx = x - mouse.x, dy = y - mouse.y, d2 = dx * dx + dy * dy;
          if (d2 < R2 && d2 > 0.01) { const f = (1 - d2 / R2) * 6 / Math.sqrt(d2); vx += dx * f; vy += dy * f; }
        }
        vx *= 0.86; vy *= 0.86; x += vx; y += vy;
        P[k] = x; P[k + 1] = y; P[k + 2] = vx; P[k + 3] = vy;
        energy += vx * vx + vy * vy;
        paths[B[i]].rect(x, y, size, size);
      }
      paths.forEach((p, i) => { ctx.fillStyle = COLORS[i]; ctx.fill(p); });
      // rest when settled and the cursor is away: no work at all while idle
      if ((!armed || el > 2200) && energy / n < 0.0004 && !mouse.on) { running = false; return; }
      if (visible) requestAnimationFrame(frame); else running = false;
    };
    const start = () => { if (built && visible && !running) { running = true; requestAnimationFrame(frame); } };

    hero.addEventListener("pointermove", e => { mouse.x = e.clientX; mouse.y = e.clientY + scrollY; mouse.on = true; start(); }, { passive: true });
    hero.addEventListener("pointerleave", () => { mouse.on = false; });
    hero.addEventListener("pointercancel", () => { mouse.on = false; });
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; start(); }).observe(hero);
    document.addEventListener("visibilitychange", () => { visible = !document.hidden; start(); });
    let rz = 0;
    addEventListener("resize", () => {
      clearTimeout(rz);
      rz = setTimeout(() => { if (Math.abs(hero.clientWidth - W) > 40 || Math.abs(hero.clientHeight - H) > 120) build(); }, 200);
    }, { passive: true });
    const fontReady = document.fonts ? document.fonts.load("700 100px Poppins").catch(() => {}) : Promise.resolve();
    fontReady.then(() => {
      build();
      afterBoot(() => setTimeout(() => { armed = true; t0 = performance.now(); start(); }, 250));
    });
  }

  // ---- one pointer loop for everything that follows the mouse
  const setup = $(".setup"), laptop = $(".laptop");
  let setupVisible = false;
  if (!reduce && fine) {
    let raf = 0, mx = 0, my = 0;
    addEventListener("pointermove", e => {
      mx = e.clientX / innerWidth - 0.5; my = e.clientY / innerHeight - 0.5;
      if (!raf) raf = requestAnimationFrame(() => {
        raf = 0;
        if (!hero.classList.contains("off")) {
          hero.style.setProperty("--hx", (mx * 120).toFixed(1) + "px");
          hero.style.setProperty("--hy", (my * 80).toFixed(1) + "px");
          hero.style.setProperty("--wx", (mx * -40).toFixed(1) + "px");
        }
        if (setupVisible && laptop) {
          laptop.style.setProperty("--lx", (mx * 44).toFixed(2) + "deg");
          laptop.style.setProperty("--ly", (-my * 18).toFixed(2) + "deg");
        }
      });
    }, { passive: true });
  }

  // ---- gentle 3D tilt; the element's box is measured once per hover, not per move
  if (!reduce && fine) {
    let scrolled = 0;
    addEventListener("scroll", () => { scrolled++; }, { passive: true });
    for (const el of $$(".tilt")) {
      const max = parseFloat(el.dataset.max || "5");
      let r = 0, px = 0, py = 0, box = null, seen = -1;
      const apply = () => {
        r = 0;
        if (!box || seen !== scrolled) { box = el.getBoundingClientRect(); seen = scrolled; }
        const x = clamp((px - box.left) / box.width, 0, 1), y = clamp((py - box.top) / box.height, 0, 1);
        el.style.setProperty("--ry", ((x - 0.5) * 2 * max).toFixed(2) + "deg");
        el.style.setProperty("--rx", (-(y - 0.5) * 2 * max).toFixed(2) + "deg");
        el.style.setProperty("--gx", (x * 100).toFixed(1) + "%");
        el.style.setProperty("--gy", (y * 100).toFixed(1) + "%");
      };
      el.addEventListener("pointerenter", () => { box = null; el.classList.add("active"); });
      el.addEventListener("pointermove", e => { px = e.clientX; py = e.clientY; if (!r) r = requestAnimationFrame(apply); }, { passive: true });
      el.addEventListener("pointerleave", () => {
        el.classList.remove("active");
        el.style.setProperty("--rx", "0deg");
        el.style.setProperty("--ry", "0deg");
      });
    }
  }

  // ---- typewriter
  const typeInto = (node, text, speed, done) => {
    if (reduce) { node.textContent = text; done && done(); return; }
    let i = 0;
    const step = () => { node.textContent = text.slice(0, ++i); i < text.length ? setTimeout(step, speed) : done && done(); };
    step();
  };
  const str = $(".echo .str");
  if (str) afterBoot(() => setTimeout(() => typeInto(str, str.dataset.type, 45), reduce ? 0 : 900));

  // ---- counters
  const count = el => {
    const to = +el.dataset.to, suf = el.dataset.suffix || "";
    if (reduce || to === 0) { el.textContent = to + suf; return; }
    const t0 = performance.now(), dur = 1400;
    const tick = t => {
      const p = Math.min(1, (t - t0) / dur);
      el.textContent = Math.round(to * (1 - Math.pow(1 - p, 3))) + suf;
      if (p < 1) requestAnimationFrame(tick);
    };
    el.textContent = "0" + suf;
    requestAnimationFrame(tick);
  };

  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; };

  // ---- the terminal: plays fastfetch (with the Arch logo) and a few of my commands, then hands you the keyboard
  const shBody = $("#shBody"), shOut = $("#shOut"), shIn = $("#shIn"), shLine = $("#shLine"), shCwd = $("#shCwd");
  let shRun = () => {};
  if (shBody) {
    const ARCH = [
      "                  -`",
      "                 .o+`",
      "                `ooo/",
      "               `+oooo:",
      "              `+oooooo:",
      "              -+oooooo+:",
      "            `/:-:++oooo+:",
      "           `/++++/+++++++:",
      "          `/++++++++++++++:",
      "         `/+++ooooooooooooo/`",
      "        ./ooosssso++osssssso+`",
      "       .oossssso-````/ossssss+`",
      "      -osssssso.      :ssssssso.",
      "     :osssssss/        osssso+++.",
      "    /ossssssss/        +ssssooo/-",
      "  `/ossssso+/:-        -:/+osssso+-",
      " `+sso+:-`                 `.-/+oso:",
      "`++:.                           `-/+/",
      ".`                                 `/",
    ];
    // Arch blue, light at the peak and deep at the base
    const ARCH_STOPS = [[0, [165, 232, 255]], [0.45, [3, 177, 252]], [0.75, [23, 147, 209]], [1, [0, 122, 255]]];
    const archColor = t => {
      let j = 0; while (j < ARCH_STOPS.length - 2 && t > ARCH_STOPS[j + 1][0]) j++;
      const [a, ca] = ARCH_STOPS[j], [b, cb] = ARCH_STOPS[j + 1], k = (t - a) / (b - a);
      return "rgb(" + ca.map((v, i) => Math.round(v + (cb[i] - v) * k)).join(",") + ")";
    };
    const HOME = "/home/bipul";
    const DIRS = {
      [HOME]: ["Projects/", "Books/", "Lectures/", "building/", "now.txt", ".motto", ".config/"],
      [HOME + "/Projects"]: ["fixionary/", "zero-to-hero/", "awsmgr-tui/"],
      [HOME + "/Projects/fixionary"]: ["README"],
      [HOME + "/Projects/zero-to-hero"]: ["README"],
      [HOME + "/Projects/awsmgr-tui"]: ["README"],
      [HOME + "/building"]: ["mwx/"],
      [HOME + "/building/mwx"]: ["README", "if_mwx.c", "if_mwxreg.h"],
      [HOME + "/Books"]: ["the-cathedral-and-the-bazaar.epub", "free-as-in-freedom.pdf", "hamlet.txt"],
      [HOME + "/Lectures"]: ["how-language-works.md", "phonetics-101.md"],
      [HOME + "/.config"]: ["hypr/", "nvim/", "fastfetch/", "zsh/"],
    };
    const out = () => { const o = mk("div", "out on"); shOut.append(o); return o; };
    const text = (t, cls) => { const o = mk("div", "sh-pre" + (cls ? " " + cls : ""), t); shOut.append(o); return o; };
    const FILES = {
      [HOME + "/now.txt"]: () => { const o = out(); o.append(mk("span", "", "exploring")); [["AOSP", "k-a"], ["Custom ROMs", "k-b"], ["OpenBSD", "k-c"], ["the Linux kernel", "k-d"]].forEach(([t, k]) => o.append(mk("span", "chip " + k, t))); },
      [HOME + "/.motto"]: () => out().append(mk("span", "motto-line", "“Software, like language, belongs to everyone who uses it.”")),
      [HOME + "/building/mwx/README"]: () => { const o = out(); o.append(mk("span", "chip k-c", "mwx"), mk("span", "", "an OpenBSD Wi-Fi driver for my laptop's MT7920 chip, written with Claude")); },
      [HOME + "/Projects/fixionary/README"]: "Fixionary: an offline English dictionary.\nNo ads, no tracking, no internet permission. GPL-3.0.",
      [HOME + "/Projects/zero-to-hero/README"]: "Zero to Hero: SIPs and mutual funds, explained in plain English. For education only.",
      [HOME + "/Projects/awsmgr-tui/README"]: "awsmgr-tui: a keyboard-driven terminal UI for AWS EC2.",
      [HOME + "/Books/hamlet.txt"]: "To be, or not to be, that is the question:\nWhether 'tis nobler in the mind to suffer\nThe slings and arrows of outrageous fortune…",
      [HOME + "/Lectures/how-language-works.md"]: "# How language works\n\nWords are shared software: everyone runs them, nobody owns them.",
      [HOME + "/Lectures/phonetics-101.md"]: "# Phonetics 101\n\n/ˈfɹiː/: free, as in freedom.",
    };
    const LSBLK = "NAME          SIZE TYPE  MOUNTPOINTS\nnvme0n1     476.9G disk\n├─nvme0n1p1     2G part  /boot\n└─nvme0n1p2 474.9G part\n  └─root    474.9G crypt /home\n                         /";
    let cwd = HOME;
    const hist = []; let hi = 0;
    const tPage = Date.now();
    const pretty = p => p === HOME ? "~" : p.startsWith(HOME + "/") ? "~" + p.slice(HOME.length) : p;
    const resolve = arg => {
      if (!arg || arg === "~") return HOME;
      const parts = arg.startsWith("/") ? [] : (arg.startsWith("~") ? HOME : cwd).split("/").filter(Boolean);
      for (const seg of arg.replace(/^~\/?/, "").split("/")) {
        if (!seg || seg === ".") continue;
        if (seg === "..") parts.pop(); else parts.push(seg);
      }
      return "/" + parts.join("/");
    };
    const parentHas = p => { const i = p.lastIndexOf("/"); return (DIRS[p.slice(0, i) || "/"] || []).some(e => e.replace(/\/$/, "") === p.slice(i + 1)); };
    const uptime = () => { const s = Math.floor((Date.now() - tPage) / 1000), m = Math.floor(s / 60); return (m ? `${m} min${m > 1 ? "s" : ""}, ` : "") + `${s % 60} sec${s % 60 === 1 ? "" : "s"}`; };

    const fastfetch = () => {
      const w = mk("div", "sh-ff");
      const logo = mk("pre", "sh-arch"); logo.setAttribute("aria-hidden", "true");
      ARCH.forEach((l, i) => { const s = mk("span", "", l); s.style.setProperty("--c", archColor(i / (ARCH.length - 1))); s.style.setProperty("--i", i); logo.append(s); });
      const info = mk("div", "sh-info");
      const title = mk("p", "sh-ff-title"); title.append(mk("b", "", "bipul"), document.createTextNode("@"), mk("b", "", "ideapad"));
      info.append(title);
      [[["OS", "Arch Linux · CachyOS x86_64"], ["Kernel", "Linux 7.3.8-cachyos"], ["Uptime", uptime() + " on this page"], ["Shell", "zsh 5.9"], ["WM", "Hyprland + Quickshell"]],
       [["CPU", "AMD Ryzen 5 7520U (8)"], ["GPU", "AMD Radeon 610M"], ["Memory", "16 GB LPDDR5"], ["Editor", "Neovim"]],
       [["Day job", "Asst. Professor of English"], ["Night job", "OpenBSD Wi-Fi driver"], ["Trackers", "0"]]].forEach(g => {
        info.append(mk("div", "sh-sep"));
        const dl = mk("dl");
        g.forEach(([k, v]) => { const d = mk("div"); d.append(mk("dt", "", k), mk("dd", "", v)); dl.append(d); });
        info.append(dl);
      });
      const blocks = mk("p", "sh-blocks"); blocks.setAttribute("aria-hidden", "true");
      for (let i = 0; i < 8; i++) blocks.append(mk("i"));
      info.append(blocks);
      [...info.children].forEach((c, i) => c.style.setProperty("--i", i));
      w.append(logo, info);
      shOut.append(w);
    };
    const CMDS = {
      help: () => text("fastfetch   whoami   ls [-a] [dir]   pwd   cd <dir>   cat <file>\nlsblk   uname -a   date   echo   history   clear", "dim"),
      fastfetch, neofetch: fastfetch,
      whoami: () => { const o = out(); o.append(mk("b", "", "Bipul"), mk("span", "", "·"), mk("span", "", "teaches English by day, takes machines apart by night")); },
      ls: args => {
        const all = args.includes("-a"), name = args.find(a => !a.startsWith("-")), t = resolve(name || ".");
        if (t in FILES) return text(t.split("/").pop());
        if (!(t in DIRS)) return text(`ls: cannot access '${name}': No such file or directory`, "err");
        const row = mk("div", "sh-ls");
        for (const e of (all ? ["./", "../", ...DIRS[t]] : DIRS[t].filter(x => !x.startsWith(".")))) {
          row.append(mk("span", e.endsWith("/") ? "d" : e.startsWith(".") ? "h" : "", e.replace(/\/$/, "")));
        }
        shOut.append(row);
      },
      pwd: () => text(cwd),
      cd: args => {
        const t = resolve(args[0]);
        if (t in FILES) return text(`cd: not a directory: ${args[0]}`, "err");
        if (!(t in DIRS)) return text(`cd: no such file or directory: ${args[0]}`, "err");
        cwd = t; shCwd.textContent = pretty(cwd);
      },
      cat: args => {
        if (!args[0]) return text("cat: which file? try: cat now.txt", "err");
        const t = resolve(args[0]), f = FILES[t];
        if (typeof f === "function") return f();
        if (f) return text(f, "ink");
        if (t in DIRS) return text(`cat: ${args[0]}: Is a directory`, "err");
        if (parentHas(t)) return text(`cat: ${args[0]}: binary file, best opened in a proper reader`, "dim");
        text(`cat: ${args[0]}: No such file or directory`, "err");
      },
      lsblk: () => text(LSBLK, "ink"),
      clear: () => shOut.replaceChildren(),
      uname: args => {
        if (!args.includes("-a")) return text("Linux");
        const o = out(); o.append(mk("span", "chip k-d", "CachyOS"), mk("span", "chip k-b", "Hyprland"), mk("span", "", "hardened by hand, broken on purpose, fixed with patience"));
      },
      date: () => text(new Date().toString().replace(/ \(.*\)$/, "")),
      echo: args => text(args.join(" ")),
      history: () => text(hist.map((h, i) => `${String(i + 1).padStart(4)}  ${h}`).join("\n")),
      sudo: () => text("bipul is not in the sudoers file. This incident will be reported… to nobody. 0 trackers.", "err"),
      rm: () => text("rm: nice try. This page is read-only, like a good book.", "err"),
      vim: () => text("Did you mean nvim?", "dim"),
      nvim: () => text("nvim: you can check out any time you like, but you can never :q", "dim"),
      exit: () => shIn.blur(),
    };
    const echo = cmd => {
      const l = mk("div", "ln");
      l.append(mk("span", "seg u", "bipul"), mk("span", "seg h", pretty(cwd)));
      const c = mk("span", "cmd", cmd); l.append(c); shOut.append(l);
      return c;
    };
    const exec = line => {
      const [cmd, ...args] = line.trim().split(/\s+/);
      if (!cmd) return;
      hist.push(line.trim()); hi = hist.length;
      const fn = CMDS[cmd];
      fn ? fn(args) : text(`zsh: command not found: ${cmd}`, "err");
    };
    const run = line => { echo(line); exec(line); shBody.scrollTop = shBody.scrollHeight; };
    const chips = $$(".sh-chips button");
    const ready = () => {
      shLine.hidden = false;
      chips.forEach(b => { b.disabled = false; });
    };
    // the opening session types itself, like the old one did
    const OPENING = ["fastfetch", "whoami", "cat .motto"];
    shRun = (i = 0) => {
      if (i >= OPENING.length) { text("type help, or tap a command below", "dim"); return ready(); }
      const c = echo("");
      typeInto(c, OPENING[i], 55, () => {
        exec(OPENING[i]);                       // no auto-scroll here: the Arch logo stays in view
        setTimeout(() => shRun(i + 1), reduce ? 0 : OPENING[i] === "fastfetch" ? 1500 : 500);
      });
    };
    shIn.addEventListener("keydown", e => {
      if (e.key === "Enter") { const v = shIn.value; shIn.value = ""; run(v); }
      else if (e.key === "ArrowUp") { if (hi > 0) shIn.value = hist[--hi]; e.preventDefault(); }
      else if (e.key === "ArrowDown") { hi = Math.min(hist.length, hi + 1); shIn.value = hist[hi] || ""; e.preventDefault(); }
      else if (e.key === "l" && e.ctrlKey) { e.preventDefault(); CMDS.clear(); }
      else if (e.key === "Tab") {
        e.preventDefault();
        const parts = shIn.value.split(" "), last = parts[parts.length - 1];
        let pool;
        if (parts.length === 1) pool = Object.keys(CMDS);
        else {
          const sl = last.lastIndexOf("/"), dir = resolve(sl >= 0 ? last.slice(0, sl) || "/" : "."), pre = sl >= 0 ? last.slice(0, sl + 1) : "";
          pool = (DIRS[dir] || []).map(x => pre + x);
        }
        const m = pool.filter(k => k.startsWith(last));
        if (m.length === 1) { parts[parts.length - 1] = m[0]; shIn.value = parts.join(" ") + (m[0].endsWith("/") ? "" : " "); }
        else if (m.length) text(m.join("  "), "dim");
      } else if (e.key === "Escape") shIn.blur();
    });
    shBody.addEventListener("click", () => { if (!shLine.hidden && !getSelection().toString()) shIn.focus({ preventScroll: true }); });
    chips.forEach(b => b.addEventListener("click", () => run(b.dataset.cmd)));
  }

  // ---- journey: the spine fills with scroll, markers light up, a label rides the fill
  const tl = $(".timeline");
  if (tl) {
    const fill = $(".t-fill", tl), cur = $(".t-cursor", tl), curN = $(".t-cursor-n", tl), curL = $(".t-cursor-l", tl);
    const items = $$(".t-item", tl).map(li => ({ li, m: $(".t-marker", li), n: li.dataset.n, label: li.dataset.label, y: 0, shown: false, lit: false }));
    let H = 0, top = 0, last = -1, raf = 0, active = false;
    const measure = () => {          // layout reads happen only here (load/resize), never per frame
      H = tl.offsetHeight;
      top = 0; for (let n = tl; n; n = n.offsetParent) top += n.offsetTop; // offsets ignore reveal transforms
      items.forEach(it => { it.y = it.li.offsetTop + it.m.offsetTop + it.m.offsetHeight / 2; });
    };
    const tick = (el, text, up) => {
      if (el.textContent === text) return;
      el.textContent = text;
      if (reduce) return;
      el.classList.remove("up", "down"); void el.offsetWidth; el.classList.add(up ? "up" : "down");
    };
    const frame = () => {
      raf = 0;
      const y = clamp(scrollY + innerHeight * 0.55 - top, 0, H);   // fill follows a line just below mid-screen
      fill.style.setProperty("--p", (H ? y / H : 0).toFixed(4));
      let idx = -1, snap = false;
      items.forEach((it, i) => {
        const lit = y >= it.y - 2;
        if (lit !== it.lit) { it.lit = lit; it.li.classList.toggle("lit", lit); }
        if (!it.shown && y >= it.y - innerHeight * 0.35) { it.shown = true; it.li.classList.add("in"); }
        if (lit) idx = i;
        if (Math.abs(y - it.y) < 34) snap = true;
      });
      cur.style.setProperty("--cy", y.toFixed(1) + "px");
      cur.classList.toggle("on", y > 0 && y < H);
      cur.classList.toggle("snap", snap);
      const i = Math.max(0, idx);
      if (i !== last) { const up = i > last; last = i; tick(curN, items[i].n, up); tick(curL, items[i].label, up); }
    };
    const kick = () => { if (active && !raf) raf = requestAnimationFrame(frame); };
    if (reduce) items.forEach(it => it.li.classList.add("in", "lit"));
    else {
      measure();
      new IntersectionObserver(([e]) => { active = e.isIntersecting; kick(); }, { rootMargin: "20% 0px" }).observe(tl);
      addEventListener("scroll", kick, { passive: true });
      addEventListener("resize", () => { measure(); kick(); }, { passive: true });
      addEventListener("load", () => { measure(); kick(); });
      document.fonts && document.fonts.ready.then(() => { measure(); kick(); });
    }
  }

  // ---- my setup: lid opens, laptop boots, the desktop tiles in
  if (setup) {
    const clock = $(".clock", setup);
    const setClock = () => { const d = new Date(); clock.textContent = String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"); };
    setClock(); setInterval(setClock, 30000);
    // opens every time it scrolls into view and closes again whenever it leaves, up or down
    let timers = [];
    const later = (fn, ms) => timers.push(setTimeout(fn, ms));
    new IntersectionObserver(([e]) => {
      setupVisible = e.isIntersecting;
      setup.classList.toggle("asleep", !e.isIntersecting);
      timers.forEach(clearTimeout); timers = [];
      if (reduce) { setup.classList.add("open", "on"); return; }
      if (e.isIntersecting) {
        setup.classList.add("open");
        later(() => setup.classList.add("boot"), 1100);
        later(() => setup.classList.add("on"), 2500);
      } else {
        setup.classList.remove("on", "boot");          // screen goes dark first,
        later(() => setup.classList.remove("open"), 250); // then the lid shuts
      }
    }, { threshold: 0.35 }).observe(setup);
  }

  // ---- curious about: a two-sided card (words / machines) and a dictionary entry for each term
  const cq = $(".curious");
  if (cq) {
    root.classList.add("js-flip");
    const flip = $(".flip", cq), btns = $$(".fs-btn", cq);
    const faces = { words: $(".face-words", cq), machines: $(".face-machines", cq) };
    const show = side => {
      flip.dataset.side = side;
      cq.dataset.side = side;
      btns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.side === side)));
      for (const [k, f] of Object.entries(faces)) { f.inert = k !== side; f.setAttribute("aria-hidden", String(k !== side)); }
    };
    btns.forEach(b => b.addEventListener("click", () => show(b.dataset.side)));
    show("words");
    requestAnimationFrame(() => requestAnimationFrame(() => cq.classList.add("ready"))); // no flip animation on load

    const lx = $(".lexicon", cq), word = $(".lx-word", lx), kind = $(".lx-kind", lx), full = $(".lx-full", lx), def = $(".lx-def", lx);
    let picked = null, shown = null;
    const render = t => {
      if (t === shown) return;
      shown = t;
      word.textContent = t.textContent;
      kind.textContent = t.dataset.kind || "";
      full.replaceChildren();
      full.hidden = !t.dataset.full;
      // "[A]ndroid [O]pen ..." → the bracketed letters are lit
      if (t.dataset.full) for (const part of t.dataset.full.split(/(\[[^\]]+\])/)) {
        if (!part) continue;
        if (part[0] === "[") full.append(mk("b", "", part.slice(1, -1))); else full.append(document.createTextNode(part));
      }
      def.textContent = t.dataset.def || "";
      if (!reduce) { lx.classList.remove("swap"); void lx.offsetWidth; lx.classList.add("swap"); }
    };
    for (const t of $$(".term", cq)) {
      t.setAttribute("aria-pressed", "false");
      t.addEventListener("click", () => {
        if (picked) picked.setAttribute("aria-pressed", "false");
        picked = t; t.setAttribute("aria-pressed", "true"); render(t);
      });
      t.addEventListener("focus", () => render(t));
      if (fine) {
        t.addEventListener("pointerenter", () => render(t));
        t.addEventListener("pointerleave", () => { if (picked) render(picked); });
      }
    }
  }

  // ---- GAFAM wheel: a floating pie opens a dial of five slices; each slice lists where that company's data comes from
  const dlg = $("#gafam");
  if (dlg && dlg.showModal) {
    const GAFAM = [
      { k: "G", name: "Google", color: "3,177,252", owns: "Search · YouTube · Android · Chrome · Gmail · Maps",
        src: [["Search & YouTube", "every search you type and every video you watch"],
              ["Android & Maps", "where you are, from GPS, Wi-Fi and mobile towers"],
              ["Chrome", "your browsing history, when you're signed in with sync on"],
              ["Gmail & Contacts", "who you write to, and who you know"],
              ["Ads & Analytics", "what you do on millions of other websites and apps that use Google's tools"],
              ["Assistant", "your voice, when audio recording is turned on"]],
        alt: ["CalyxOS", "Firefox", "DuckDuckGo", "Organic Maps"] },
      { k: "A", name: "Apple", color: "168,85,247", owns: "iPhone · Mac · iCloud · App Store · Apple Pay",
        src: [["Apple Account", "your name, email, phone number, address and payment cards"],
              ["App Store & media", "what you buy, download, play and listen to"],
              ["Your devices", "serial number and model, plus usage and crash reports if you share them"],
              ["Apple's own ads", "your App Store and Apple News activity, used to target ads"],
              ["Location", "Find My, Maps and other location features"],
              ["iCloud", "backups, photos and messages, not end-to-end encrypted unless you turn on Advanced Data Protection"]],
        note: "Apple collects less than the others, but you still trust one company with a lot.",
        alt: ["Linux", "CalyxOS", "Nextcloud"] },
      { k: "F", name: "Facebook", sub: "now Meta", color: "77,163,255", owns: "Facebook · Instagram · WhatsApp · Messenger · Threads",
        src: [["Everything you share", "posts, photos, likes, comments and who you follow"],
              ["Your contacts", "your phone's address book, if you let an app upload it"],
              ["Meta Pixel & SDK", "what you do on other websites and apps that use Meta's tools"],
              ["Your device", "model, battery level, signal strength, nearby Wi-Fi and Bluetooth, IP address"],
              ["WhatsApp", "messages are end-to-end encrypted, but your number, contacts and usage are collected"],
              ["People without accounts", "Meta also receives data about non-users, through other sites and contact uploads"]],
        alt: ["Signal", "Mastodon", "Pixelfed"] },
      { k: "A", name: "Amazon", color: "244,114,182", owns: "Shopping · Alexa · Prime Video · Kindle · Ring",
        src: [["Shopping", "every order, search, product you looked at and wish list"],
              ["Alexa", "recordings of your voice requests, saved until you delete them"],
              ["Kindle", "what you read, how far you got and what you highlight"],
              ["Prime Video & Music", "what you watch and listen to"],
              ["Ring", "video and sound from cameras at your door"],
              ["Addresses & payments", "where you live, who you send gifts to and how you pay"]],
        alt: ["Local shops", "Calibre", "Home Assistant"] },
      { k: "M", name: "Microsoft", color: "52,211,153", owns: "Windows · Office · Bing · Edge · LinkedIn · GitHub · Xbox",
        src: [["Windows", "diagnostic data from every PC, plus an advertising ID"],
              ["Bing & Edge", "your searches and browsing"],
              ["Microsoft 365", "email, files and calls kept in Outlook, OneDrive and Teams"],
              ["LinkedIn", "your career, contacts and job history"],
              ["GitHub", "the code you publish and how you use the site (my code too)"],
              ["Xbox", "what you play, and how"]],
        alt: ["Linux", "LibreOffice", "Codeberg"] },
    ];
    const svgNS = "http://www.w3.org/2000/svg";
    const ring = $(".gf-ring", dlg), dial = $(".gf-dial", dlg), wheel = $(".gf-wheel", dlg);
    const big = $(".gf-c-big", dlg), small = $(".gf-c-small", dlg);
    const intro = $(".gf-intro", dlg), detail = $(".gf-detail", dlg), names = $(".gf-names", dlg);
    const R = 86, C = 2 * Math.PI * R, SPAN = 72, GAP = 5;
    let sel = -1, rot = 0, opener = null;
    const segs = [], keys = [];

    GAFAM.forEach((g, i) => {
      const start = -90 + i * SPAN, mid = start + SPAN / 2;
      g.mid = mid;
      const c = document.createElementNS(svgNS, "circle");
      c.setAttribute("cx", 120); c.setAttribute("cy", 120); c.setAttribute("r", R);
      c.setAttribute("transform", `rotate(${start + GAP / 2} 120 120)`);
      c.setAttribute("class", "gf-seg");
      c.style.setProperty("--d", (C * (SPAN - GAP) / 360).toFixed(2));
      c.style.setProperty("--i", i);
      c.style.setProperty("--c", g.color);
      c.addEventListener("click", () => pick(i));
      ring.append(c); segs.push(c);

      const b = mk("button", "gf-key");
      b.type = "button";
      b.style.setProperty("--a", mid + "deg");
      b.style.setProperty("--i", i);
      b.style.setProperty("--c", g.color);
      b.setAttribute("aria-label", g.name);
      b.append(mk("span", "", g.k));
      b.addEventListener("click", () => pick(i));
      dial.append(b); keys.push(b);

      const li = mk("li"), nb = mk("button", "gf-name");
      nb.type = "button";
      nb.style.setProperty("--c", g.color);
      nb.style.setProperty("--i", i);
      nb.append(mk("b", "", g.k), document.createTextNode(g.name.slice(1)));
      if (g.sub) nb.append(mk("small", "", g.sub));
      nb.addEventListener("click", () => pick(i));
      li.append(nb); names.append(li);
    });

    const turnTo = i => {   // the chosen slice swings round to face the panel, by the shortest way
      const target = (matchMedia("(max-width: 640px)").matches ? 90 : 0) - GAFAM[i].mid;
      let d = ((target - rot) % 360 + 540) % 360 - 180;
      rot += d;
      wheel.style.setProperty("--rot", rot + "deg");
    };
    const pick = i => {
      sel = i;
      const g = GAFAM[i];
      dlg.style.setProperty("--c", g.color);
      dlg.classList.add("has-sel");
      segs.forEach((s, j) => s.classList.toggle("on", j === i));
      keys.forEach((k, j) => k.setAttribute("aria-pressed", String(j === i)));
      big.textContent = g.k; small.textContent = g.name;
      turnTo(i);

      const head = mk("div", "gf-head");
      const badge = mk("span", "gf-badge", g.k);
      const ht = mk("div");
      const h3 = mk("h3", "", g.name);
      if (g.sub) h3.append(mk("small", "", g.sub));
      ht.append(h3, mk("p", "gf-owns", g.owns));
      head.append(badge, ht);
      const lbl = mk("p", "gf-label", "Where your data comes from");
      const ul = mk("ul", "gf-src");
      g.src.forEach(([t, d], j) => {
        const li = mk("li");
        li.style.setProperty("--i", j);
        li.append(mk("span", "gf-n", String(j + 1).padStart(2, "0")), mk("b", "", t), mk("span", "", d));
        ul.append(li);
      });
      const parts = [head, lbl, ul];
      if (g.note) parts.push(mk("p", "gf-note", g.note));
      const alt = mk("div", "gf-alt");
      alt.append(mk("span", "gf-label", "Try instead"));
      g.alt.forEach(a => alt.append(mk("span", "gf-chip", a)));
      const nav = mk("div", "gf-nav");
      const back = mk("button", "btn", "← All five"); back.type = "button"; back.addEventListener("click", reset);
      const next = mk("button", "btn", GAFAM[(i + 1) % 5].name + " →"); next.type = "button"; next.addEventListener("click", () => pick((i + 1) % 5));
      nav.append(back, next);
      parts.push(alt, nav);
      detail.replaceChildren(...parts);
      intro.hidden = true; detail.hidden = false;
      detail.classList.remove("in"); void detail.offsetWidth; detail.classList.add("in");
    };
    const reset = () => {
      sel = -1;
      dlg.classList.remove("has-sel");
      segs.forEach(s => s.classList.remove("on"));
      keys.forEach(k => k.setAttribute("aria-pressed", "false"));
      big.textContent = "GAFAM"; small.textContent = "tap a slice";
      detail.hidden = true; intro.hidden = false;
      intro.classList.remove("in"); void intro.offsetWidth; intro.classList.add("in");
    };
    const open = i => {
      opener = document.activeElement;
      reset();
      rot = 0; wheel.style.setProperty("--rot", "0deg");
      dlg.classList.remove("go");
      dlg.showModal();
      root.classList.add("modal-open");
      requestAnimationFrame(() => requestAnimationFrame(() => {
        dlg.classList.add("go");
        if (i >= 0) setTimeout(() => pick(i), reduce ? 0 : 650);
      }));
    };
    const close = () => dlg.close();
    dlg.addEventListener("close", () => {
      root.classList.remove("modal-open"); dlg.classList.remove("go");
      if (opener && opener.focus) opener.focus();
    });
    $(".gf-close", dlg).addEventListener("click", close);
    dlg.addEventListener("click", e => { if (e.target === dlg) close(); });   // tap outside the card
    dlg.addEventListener("keydown", e => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      e.preventDefault();
      pick(((sel < 0 ? -1 : sel) + (e.key === "ArrowRight" ? 1 : 4) + (sel < 0 && e.key === "ArrowLeft" ? 1 : 0)) % 5);
    });
    for (const b of $$("[data-gafam]")) b.addEventListener("click", () => open(b.dataset.gafam === "" ? -1 : +b.dataset.gafam));

    // the floating pie shows once the hero is gone, and nudges when the "I stand for" section is in view
    const fab = $(".gafam-fab");
    root.classList.add("js-gafam");
    new IntersectionObserver(([e]) => fab.classList.toggle("on", !e.isIntersecting), { threshold: 0.05 }).observe(hero);
    const stand = $("#stand");
    if (stand) new IntersectionObserver(([e]) => fab.classList.toggle("nudge", e.isIntersecting), { threshold: 0.3 }).observe(stand);
  }

  // ---- smoothness: loops rest in sections that are off screen; a thin bar shows how far you've read
  const restIO = new IntersectionObserver(es => es.forEach(e => e.target.classList.toggle("rest", !e.isIntersecting)), { rootMargin: "120px 0px" });
  $$("main section").forEach(sec => restIO.observe(sec));
  const bar = $(".progress");
  if (bar) {
    let pr = 0, max = 1;
    const measureMax = () => { max = Math.max(1, document.documentElement.scrollHeight - innerHeight); };
    const paint = () => { pr = 0; bar.style.setProperty("--sp", clamp(scrollY / max, 0, 1).toFixed(4)); };
    addEventListener("scroll", () => { if (!pr) pr = requestAnimationFrame(paint); }, { passive: true });
    addEventListener("resize", () => { measureMax(); paint(); }, { passive: true });
    addEventListener("load", () => { measureMax(); paint(); });
    measureMax(); paint();
  }

  // ---- scroll reveal; start counters and terminal once
  let termStarted = false;
  const io = new IntersectionObserver(es => {
    for (const e of es) {
      if (!e.isIntersecting) continue;
      e.target.classList.add("seen");
      $$(".num", e.target).forEach(count);
      if (!termStarted && shBody && e.target.contains(shBody)) { termStarted = true; setTimeout(() => shRun(), 300); }
      io.unobserve(e.target);
    }
  }, { threshold: 0.12 });
  $$(".reveal").forEach(s => io.observe(s));
})();
