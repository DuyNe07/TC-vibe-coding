// The card on the app page, the full-screen player, the gallery and the PNG files.
//
// mountWrapped(host, state, actions) - call it again with a new state to redraw the card.
//   state   = { status: "none" | "running" | "ready", data: {...} }  (data: see mock.js)
//   actions = { create() }  the user pressed "Khởi tạo Wrapped của tôi"

const ICON = {
  close: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
};
const isDark = (html) => /^<section[^>]*--fg:#FFFFFF/.test(html); // white lettering: the bar has to be white too
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

let fontsReady; // fonts of a shadow root must be registered on the document
function loadFonts() {
  fontsReady ||= Promise.all(WRAPPED_FONTS.map(async (f) => {
    const face = new FontFace(f.family, `url(data:font/woff2;base64,${f.data})`, { weight: f.weight, unicodeRange: f.range });
    document.fonts.add(await face.load());
  }));
  return fontsReady;
}

/** Long names and big numbers shrink until they fit their place. */
function fit(root) {
  for (const el of root.querySelectorAll("[data-fit]")) {
    const room = Number(el.dataset.fit), size = parseFloat(getComputedStyle(el).fontSize);
    if (el.offsetWidth > room) el.style.fontSize = `${Math.floor((size * room) / el.offsetWidth)}px`;
  }
}

function countUp(root) {
  if (still()) return;
  for (const el of root.querySelectorAll("[data-count]")) {
    const goal = Number(el.dataset.count), start = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - start) / 1300), eased = 1 - (1 - p) ** 3;
      el.textContent = num(p < 1 ? Math.round(goal * eased) : goal);
      if (p < 1 && el.isConnected) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}

/** One page as a PNG of 1080 x 1920, drawn by the browser itself from the same HTML and CSS. */
async function toPng(root, html) {
  const holder = document.createElement("div");
  holder.style.cssText = "position:fixed;left:-9999px;top:0;width:540px;height:960px";
  holder.innerHTML = html;
  root.append(holder);
  fit(holder);
  const body = new XMLSerializer().serializeToString(holder.firstElementChild);
  holder.remove();
  const faces = WRAPPED_FONTS.map((f) => `@font-face{font-family:"${f.family}";font-weight:${f.weight};unicode-range:${f.range};src:url(data:font/woff2;base64,${f.data})}`).join("");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 540 960"><foreignObject width="540" height="960"><div xmlns="http://www.w3.org/1999/xhtml" class="w"><style>${faces}${WRAPPED_CSS.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</style>${body}</div></foreignObject></svg>`;
  const image = new Image();
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await image.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: 1080, height: 1920 });
  const pen = canvas.getContext("2d");
  pen.drawImage(image, 0, 0); // Safari paints the embedded fonts only from the second time on
  await pause(120);
  pen.clearRect(0, 0, 1080, 1920);
  pen.drawImage(image, 0, 0);
  return new Promise((done, fail) => canvas.toBlob((blob) => (blob ? done(blob) : fail(new Error("PNG"))), "image/png"));
}

function download(blob, name) {
  const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

// who has already opened theirs on this browser: the card then offers the way straight to the pictures
const seenKey = (data) => `tc-wrapped-${data.year}-${data.name}-${data.workedDays}`;
const seen = (data) => { try { return localStorage.getItem(seenKey(data)) === "1"; } catch { return false; } };
const markSeen = (data) => { try { localStorage.setItem(seenKey(data), "1"); } catch { /* private window: asked again */ } };

function openPlayer(root, data, toGallery, onClose) {
  const dialog = document.createElement("dialog");
  dialog.setAttribute("aria-label", "Wrapped đi làm 2026");
  dialog.tabIndex = -1;
  root.append(dialog);
  const steps = wrappedSteps(data), last = steps.length; // last = the gallery
  const pages = steps.filter((p) => !p.story); // what can be saved
  let at = -1, moving = false, saving = false;

  const fileName = (i) => `wrapped-2026-${String(i + 1).padStart(2, "0")}-${pages[i].key}.png`;
  const hint = (text) => {
    dialog.querySelector(".hint")?.remove();
    const note = Object.assign(document.createElement("div"), { className: "hint", textContent: text });
    note.setAttribute("role", "status");
    dialog.append(note);
    setTimeout(() => note.remove(), 2600);
  };
  const save = async (indexes, button) => {
    if (saving) return;
    saving = true;
    if (button) button.disabled = true;
    const label = button?.textContent;
    try {
      for (const [n, i] of indexes.entries()) {
        if (button) button.textContent = `Đang lưu ${n + 1}/${indexes.length}`;
        download(await toPng(root, pages[i].draw(data)), fileName(i));
        await pause(250); // browsers drop downloads that start at the same moment
      }
      hint(indexes.length > 1 ? `Đã lưu ${indexes.length} ảnh` : "Đã lưu ảnh");
    } catch {
      hint("Chưa lưu được ảnh. Hãy thử lại bằng Chrome hoặc Edge.");
    } finally {
      saving = false;
      if (button) Object.assign(button, { disabled: false, textContent: label });
    }
  };

  const measure = () => {
    dialog.style.setProperty("--k", Math.min(innerWidth / 540, innerHeight / 960));
    for (const thumb of dialog.querySelectorAll(".thumb")) thumb.style.setProperty("--k", thumb.clientWidth / 540);
  };
  const part = (chapter) => { // how far this chapter is, 0..1
    const own = steps.map((p, i) => (p.chapter === chapter ? i : -1)).filter((i) => i >= 0);
    return own.length ? Math.max(0, Math.min(1, (at - own[0] + 1) / own.length)) : 0;
  };
  const tools = (light) => `<div class="bar" style="--ui:${light ? "#fff" : INK.cham}"><div class="steps">${CHAPTERS.map((name, c) => (steps.some((p) => p.chapter === c) ? `<div style="flex:${steps.filter((p) => p.chapter === c).length + 6}"><i><u style="width:${part(c) * 100}%"></u></i>${name}</div>` : "")).join("")}</div><button class="shut" data-do="close" aria-label="Đóng Wrapped">${ICON.close}</button></div>`;

  function show(index) {
    at = index;
    if (at === last) {
      dialog.style.setProperty("--bg", "#fff");
      dialog.innerHTML = tools(false) + `<div class="gallery"><h2>Lưu Wrapped của bạn</h2><div class="acts"><button class="solid" data-do="all">Tải tất cả ${pages.length} ảnh</button><button class="line" data-do="restart">Xem lại từ đầu</button></div>
        <div class="thumbs">${pages.map((p, i) => `<button data-page="${i}" aria-label="Tải ảnh ${p.title}"><span class="thumb">${p.draw(data)}</span>${p.title}</button>`).join("")}</div></div>`;
    } else {
      const html = steps[at].draw(data, true);
      dialog.innerHTML = tools(isDark(html)) + `<div class="stage play${html.includes("data-pick") ? " ask" : ""}" aria-live="polite">${html}</div>
        ${at ? `<button class="go prev" data-do="prev" aria-label="Trang trước"></button>` : ""}<button class="go next" data-do="next" aria-label="Trang tiếp theo"></button>`;
      dialog.style.setProperty("--bg", dialog.querySelector(".s").style.getPropertyValue("--bg"));
    }
    dialog.focus(); // the pressed button is gone: without this the arrow keys go nowhere
    measure();
    fit(dialog);
    if (at < last) countUp(dialog);
  }

  async function go(index) {
    if (moving || index < 0 || index > last || index === at) return;
    if (!still() && at >= 0) {
      moving = true;
      const next = index === last ? "#fff" : /--bg:(#\w+)/.exec(steps[index].draw(data))[1];
      const warp = Object.assign(document.createElement("div"), { className: "warp", innerHTML: range(12).map((i) => `<i style="animation-delay:${i * 18}ms"></i>`).join("") });
      warp.style.setProperty("--next", next);
      warp.style.zIndex = 5;
      dialog.append(warp);
      await pause(640);
      moving = false;
    }
    if (dialog.isConnected) show(index);
  }

  const act = { prev: () => go(at - 1), next: () => go(at + 1), restart: () => go(0), close: () => dialog.close(), all: (b) => save(range(pages.length), b) };
  dialog.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.pick) {
      const picks = button.parentElement, right = Number(picks.dataset.right), hit = Number(button.dataset.pick) === right;
      if (picks.querySelector(".yes")) return; // answered already
      if (!hit) button.classList.add("no");
      picks.children[right].classList.add("yes");
      dialog.querySelector(".verdict").textContent = hit ? picks.dataset.hit : picks.dataset.miss;
    } else if (button.dataset.page) save([Number(button.dataset.page)]);
    else act[button.dataset.do]?.(button);
  });
  dialog.addEventListener("keydown", (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1, PageDown: 1, PageUp: -1 }[event.key];
    if (step && at < last) go(at + step);
    else if (event.key === "ArrowLeft" && at === last) go(at - 1);
  });
  let startX = 0;
  dialog.addEventListener("touchstart", (event) => { startX = event.changedTouches[0].clientX; }, { passive: true });
  dialog.addEventListener("touchend", (event) => {
    const moved = event.changedTouches[0].clientX - startX;
    if (Math.abs(moved) > 60 && at < last) go(at + (moved < 0 ? 1 : -1));
  });
  addEventListener("resize", measure);
  dialog.addEventListener("close", () => { removeEventListener("resize", measure); dialog.remove(); onClose(); });

  dialog.showModal();
  markSeen(data);
  show(toGallery ? last : 0);
}

/** The weaving loom, `progress` 0..1 of the cloth done. How long the work takes is not known, so no percentage is shown. */
function loom(progress) {
  const rows = 10, cols = 60, done = progress * rows, colours = [INK.cham, INK.nghe, INK.moc, INK.gach];
  const width = 1200, cw = width / cols, rh = 20;
  let cells = range(cols).map((c) => `<rect x="${c * cw + 6}" y="0" width="${cw - 12}" height="210" fill="${INK.moc}" opacity=".7"/>`).join("");
  for (const r of range(Math.ceil(done))) {
    const share = Math.min(1, done - r), y = 205 - (r + 1) * rh, colour = colours[(r >> 1) % 4], n = Math.floor(cols * share);
    for (const k of range(n)) { const c = r % 2 ? cols - 1 - k : k; cells += (c + r) % 2 ? `<rect x="${c * cw}" y="${y}" width="${cw}" height="${rh - 2}" fill="${colour}"/>` : `<rect x="${c * cw + 5}" y="${y}" width="${cw - 10}" height="${rh}" fill="${INK.sen}"/><rect x="${c * cw + 6}" y="${y}" width="${cw - 12}" height="${rh}" fill="${INK.moc}"/>`; }
    if (share < 1) { const x = r % 2 ? width - n * cw : n * cw; cells += `<path d="M${x - 70} ${y + 9}Q${x} ${y - 16} ${x + 70} ${y + 9}Q${x} ${y + 34} ${x - 70} ${y + 9}Z" fill="${INK.cham}"/><rect x="${x - 26}" y="${y + 3}" width="52" height="12" fill="${colour}"/>`; }
  }
  return `<svg viewBox="0 0 1200 210" preserveAspectRatio="none" aria-hidden="true">${cells}</svg>`;
}

function card(state) {
  if (state.status === "running") {
    return `<div class="poster"><div class="loom" role="status"><h2>Đang dệt Wrapped của bạn</h2><p>Có thể mất vài phút. Hãy để nguyên trang này.</p><div class="cloth">${loom(0)}</div></div></div>`;
  }
  const ready = state.status === "ready", again = ready && seen(state.data);
  return `<div class="poster"><svg class="bg" viewBox="0 0 640 380" preserveAspectRatio="xMaxYMid meet"><defs>${gingham("wp-poster-a", INK.cham, INK.moc, 6)}${houndstooth("wp-poster-b", INK.gach, INK.nghe, 6)}</defs>
    <g transform="rotate(-6 320 190)">${stitched("20", 40, 280, 290, "url(#wp-poster-a)", INK.moc)}${stitched("26", 326, 306, 290, "url(#wp-poster-b)", INK.moc)}</g></svg>
    <div class="txt"><h2>${ready ? "Wrapped của bạn đã dệt xong" : "Wrapped đi làm 2026"}</h2><p>${again ? "Xem lại câu chuyện, hoặc vào thẳng bộ ảnh để tải về." : ready ? "Mở ra xem một năm đi làm của bạn. Bấm vào màn hình để qua trang." : "Một năm chấm công của bạn, kể lại bằng vải. Khởi tạo có thể mất vài phút."}</p>
    <div class="acts">${again ? '<button class="solid" data-do="gallery">Xem bộ ảnh của tôi</button><button class="line" data-do="open">Xem lại từ đầu</button>' : `<button class="solid" data-do="${ready ? "open" : "create"}">${ready ? "Mở Wrapped của tôi" : "Khởi tạo Wrapped của tôi"}</button>`}</div></div></div>`;
}

async function mountWrapped(host, state, actions = {}) {
  await loadFonts();
  const shadow = host.shadowRoot || host.attachShadow({ mode: "open" });
  let root = shadow.querySelector(".w");
  if (!root) {
    shadow.innerHTML = `<style>${WRAPPED_CSS}</style><div class="w"><div class="home"></div></div>`;
    root = shadow.querySelector(".w");
  }
  const home = root.querySelector(".home");
  home.innerHTML = card(state);
  const cloth = home.querySelector(".cloth"), start = performance.now();
  const weave = () => { // slower and slower, never finished: only the result ends it
    if (!cloth?.isConnected) return;
    cloth.innerHTML = loom(1 - Math.exp(-(performance.now() - start) / 45000));
    setTimeout(weave, 120);
  };
  if (cloth) weave();
  home.onclick = (event) => {
    const what = event.target.closest("button")?.dataset.do;
    if (what === "open" || what === "gallery") openPlayer(root, state.data, what === "gallery", () => { home.innerHTML = card(state); });
    if (what === "create") actions.create?.();
  };
}
