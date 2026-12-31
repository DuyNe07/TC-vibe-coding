// The pages of the Wrapped. Every page is a pure function: data -> HTML of a 540 x 960 stage in its FINAL state;
// movement is only added by CSS under ".play". So the same HTML is shown, shrunk in the gallery and saved as PNG.
// Art is drawn with overflow visible: on a wide screen it runs past the stage and fills the window.

const INK = { cham: "#1D1A6B", nghe: "#FFC400", sen: "#FF66B3", gach: "#FF4B1F", ngoc: "#00B28A", troi: "#9AD7FF", moc: "#FFFFFF", nhat: "#CFCBF5" };

const esc = (text) => String(text ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const num = (value) => Number(value).toLocaleString("vi-VN", { maximumFractionDigits: 1 });
const asDate = (iso) => new Date(`${iso}T00:00:00`);
const WEEKDAYS = ["Chủ nhật", "Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy"];
const longDate = (iso) => `${WEEKDAYS[asDate(iso).getDay()]}, ${asDate(iso).getDate()} tháng ${asDate(iso).getMonth() + 1}`;
const shortDate = (iso) => `${asDate(iso).getDate()}/${asDate(iso).getMonth() + 1}`;
const minutes = (clock) => { const [h, m] = clock.split(":").map(Number); return h * 60 + m; };
const range = (n) => Array.from({ length: Math.max(0, n) }, (_, i) => i);
const span = (from, to) => (from === to ? `ngày ${shortDate(from)}` : `từ ${shortDate(from)} đến ${shortDate(to)}`);
const tagName = (name) => esc(name.length > 18 ? name.trim().split(/\s+/).slice(-3).join(" ") : name);
const given = (name) => esc(name.trim().split(/\s+/).slice(-2).join(" "));

const PERCENT = '<i class="pc">%</i>'; // the % of Phudu is hair-thin
const art = (content) => `<svg class="art" viewBox="0 0 540 960" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">${content}</svg>`;

// Real cloth: `over(x, y)` says where the warp thread lies on top, the thread colours do the rest.
function cloth(id, size, repeat, over, warp, weft) {
  const paths = {};
  for (const y of range(repeat)) for (const x of range(repeat)) {
    const colour = over(x, y) ? warp(x) : weft(y);
    paths[colour] = (paths[colour] || "") + `M${x} ${y}h1.03v1.03h-1.03z`;
  }
  const cells = Object.entries(paths).map(([c, d]) => `<path fill="${c}" d="${d}"/>`).join("");
  return `<pattern id="${id}" width="${repeat}" height="${repeat}" patternUnits="userSpaceOnUse" patternTransform="scale(${size})">${cells}</pattern>`;
}
const twill = (x, y) => (((x - y) % 4) + 4) % 4 < 2;
const plain = (x, y) => (x + y) % 2 === 0;
const houndstooth = (id, a, b, size) => cloth(id, size, 8, twill, (x) => (x < 4 ? a : b), (y) => (y < 4 ? a : b));
const gingham = (id, a, b, size) => cloth(id, size, 12, plain, (x) => (x < 6 ? a : b), (y) => (y < 6 ? a : b));
const herringbone = (id, a, b, size) => cloth(id, size, 16, (x, y) => twill(x % 16 < 8 ? x : -x - 1, y), () => a, () => b);
const knit = (id, a, b, size) =>
  `<pattern id="${id}" width="20" height="16" patternUnits="userSpaceOnUse" patternTransform="scale(${size})"><rect width="20" height="16" fill="${a}"/>` +
  [-16, 0].map((y) => `<path fill="${b}" transform="translate(0 ${y})" d="M1 3Q6 6 9.4 14V25Q4 22 1 13ZM19 3Q14 6 10.6 14V25Q16 22 19 13Z"/>`).join("") + "</pattern>";

const stitched = (text, x, y, size, fill, thread, extra = "") =>
  `<g ${extra}><text x="${x}" y="${y}" font-size="${size}" class="big" fill="${fill}" stroke="${thread}" stroke-width="9" paint-order="stroke" stroke-linejoin="round">${text}</text>` +
  `<text x="${x}" y="${y}" font-size="${size}" class="big seam" fill="none" stroke="${INK.cham}" stroke-width="2.5" stroke-dasharray="11 7">${text}</text></g>`;

const page = (key, bg, fg, content) => `<section class="s s-${key}" style="--bg:${INK[bg]};--fg:${INK[fg]}">${content}</section>`;

// ---------------------------------------------------------------- 1. personal

function cover(d) {
  return page("cover", "sen", "cham", art(
    `<defs>${gingham("wp-gingham", INK.cham, INK.moc, 6)}${houndstooth("wp-hound", INK.gach, INK.nghe, 7)}</defs>` +
    stitched("20", 26, 506, 496, "url(#wp-gingham)", INK.moc, 'class="drop"') +
    stitched("26", 26, 842, 496, "url(#wp-hound)", INK.moc, 'class="drop late"')) +
    `<h2 class="t h1" style="top:78px" data-fit="476">${given(d.name)}</h2>
     <p class="t" style="top:868px">Năm 2026 của bạn, dệt từ ${num(d.workedDays)} ngày đi làm.</p>`);
}

function earliest(d) {
  const e = d.earliest;
  const rings = [[470, "gach"], [400, "sen"], [330, "moc"], [260, "gach"], [190, "sen"], [120, "moc"]];
  return page("earliest", "nghe", "cham", art(
    `<g class="sun">${rings.map(([r, c]) => `<circle cx="270" cy="1040" r="${r}" fill="${INK[c]}"/>`).join("")}` +
    `${rings.map(([r], i) => `<circle class="turn${i % 2 ? " back" : ""}" cx="270" cy="1040" r="${r - 18}" fill="none" stroke="${INK.cham}" stroke-width="5" stroke-dasharray="22 16"/>`).join("")}</g>`) +
    `<h2 class="t h2" style="top:84px">Lần chấm công sớm nhất của bạn</h2>
     <div class="t num rise" style="top:196px;font-size:226px" data-fit="476">${esc(e.time)}</div>
     <p class="t" style="top:404px"><b>${longDate(e.date)}</b><br/>${e.before ? `Hôm đó ${e.before <= 20 ? "chỉ" : "có"} ${num(e.before)} người đến trước bạn.` : "Hôm đó cả công&nbsp;ty chưa ai đến trước bạn."}</p>`);
}

function latest(d) {
  const l = d.latest;
  const windows = [];
  for (const row of range(9)) for (const col of range(33)) {
    const x = 36 + (col - 13) * 70, y = 500 + row * 82, mine = col === 17 && row === 2;
    // a fixed shuffle: the lights go out in the same order every time, yours never does
    const delay = 0.5 + ((col * 7 + row * 13) % 23) * 0.09;
    windows.push(`<rect class="${mine ? "" : "win"}" style="animation-delay:${delay}s" x="${x}" y="${y}" width="48" height="58" fill="${mine ? INK.nghe : "#2F2B94"}"/>`);
    if (mine) windows.push(`<g fill="${INK.cham}"><circle cx="${x + 24}" cy="${y + 25}" r="8"/><path d="M${x + 9} ${y + 58}v-8q0-13 15-13t15 13v8z"/></g>`);
  }
  return page("latest", "cham", "moc", art(`<rect x="-900" y="470" width="2340" height="1000" fill="#26227F"/>${windows.join("")}`) +
    `<h2 class="t h2" style="top:84px">Lần về muộn nhất của bạn</h2>
     <div class="t num rise" style="top:160px;font-size:226px;color:${INK.nghe}" data-fit="476">${esc(l.time)}</div>
     <p class="t" style="top:366px"><b>${longDate(l.date)}</b><br/>${l.after ? `Hôm đó ${l.after <= 20 ? "chỉ " : ""}còn ${num(l.after)} người về sau.` : "Hôm đó bạn là người tắt đèn."}</p>`);
}

function streak(d) {
  const s = d.streak, rows = Math.min(6, Math.max(2, Math.ceil(s.days / 6)));
  let path = "M60 530H445";
  for (const r of range(rows - 1)) path += r % 2 ? "a35 35 0 0 0 0 70H445" : "a35 35 0 0 1 0 70H95";
  const length = rows * 367 + (rows - 1) * 110, unit = length / Math.max(1, s.days), width = Math.min(15, unit * 0.4);
  return page("streak", "ngoc", "cham", art(
    `<defs><mask id="wp-sew" maskUnits="userSpaceOnUse" x="-20" y="430" width="600" height="600"><path class="sew" d="${path}" fill="none" stroke="#fff" stroke-width="40" pathLength="1" stroke-dasharray="1"/></mask></defs>
     <path d="${path}" fill="none" stroke="${INK.cham}" stroke-opacity=".16" stroke-width="${width + 8}"/>
     <path d="${path}" mask="url(#wp-sew)" fill="none" stroke="${INK.moc}" stroke-width="${width}" pathLength="${s.days * 10}" stroke-dasharray="6.4 3.6"/>
     <g class="needle" style="offset-path:path('${path}')"><path d="M-4 0Q24 -7 74 0Q24 7 -4 0Z" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="2.5"/><path d="M8 0H22" stroke="${INK.cham}" stroke-width="3" stroke-linecap="round"/></g>`) +
    `<h2 class="t h2" style="top:84px">Chuỗi chuyên cần dài nhất</h2>
     <div class="t row" style="top:154px"><span class="num" style="font-size:270px;color:${INK.moc}" data-fit="320" data-count="${s.days}">${num(s.days)}</span><span class="h1">ngày</span></div>
     <p class="t" style="top:412px">${s.days > 1 ? "Ngày nào cũng đủ" : "Đủ"} 8&nbsp;tiếng, ${span(s.from, s.to)}.</p>
     <p class="t" style="top:${rows > 5 ? 910 : 560 + rows * 70}px;font-size:23px">Mỗi mũi chỉ là một ngày.</p>`);
}

function leave(d) {
  const v = d.leave, none = !v || !v.days, days = none ? 1 : v.days, h = 400, band = h / (days * 2 + 1);
  const stripes = range(days).map((i) => `<rect class="stripe" style="animation-delay:${0.5 + i * 0.1}s" x="0" y="${band * (2 * i + 1)}" width="230" height="${band}" fill="${INK.sen}"/>`).join("");
  const fringe = range(16).map((i) => `<path d="M${7 + i * 14.4} -16V0M${7 + i * 14.4} ${h}v16" stroke="${INK.moc}" stroke-width="5"/>`).join("");
  const wave = (y, c) => `<path class="wave" d="M-960 ${y}${"q40 -34 80 0t80 0".repeat(16)}V-900H-960Z" fill="${c}"/>`;
  const parasol = range(8).map((i) => { const a = (i * Math.PI) / 4, b = a + Math.PI / 4, r = 150; return `<path d="M0 0L${r * Math.cos(a)} ${r * Math.sin(a)}Q${r * 0.98 * Math.cos((a + b) / 2)} ${r * 0.98 * Math.sin((a + b) / 2)} ${r * Math.cos(b)} ${r * Math.sin(b)}Z" fill="${i % 2 ? INK.moc : INK.gach}"/>`; }).join("");
  return page("leave", "nghe", "cham", art(
    `${wave(520, INK.moc)}${wave(496, INK.ngoc)}${wave(462, INK.troi)}
     <g transform="translate(196 548) rotate(12)"><g class="towel">${fringe}<rect width="230" height="${h}" fill="${INK.moc}"/>${stripes}</g></g>
     <g transform="translate(130 690)"><g class="spin">${parasol}<circle r="11" fill="${INK.cham}"/></g></g>`) +
    `<h2 class="t h2" style="top:84px">Kỳ nghỉ phép dài nhất</h2>` + (none
    ? `<p class="t h1" style="top:140px">Cả năm bạn chưa nghỉ phép ngày nào.</p><p class="t" style="top:330px">Chiếc khăn biển này để dành cho 2027.</p>`
    : `<div class="t row" style="top:128px"><span class="num" style="font-size:250px" data-count="${v.days}">${num(v.days)}</span><span class="h1">ngày</span></div>
     <p class="t" style="top:358px">Nghỉ ${span(v.from, v.to)}.<br/>Rất xứng đáng!</p>`));
}

function typical(d) {
  const from = minutes(d.typical.in), to = minutes(d.typical.out), stay = (to - from + 1440) % 1440;
  const at = (m, r) => { const a = ((m - 720) / 1440) * 2 * Math.PI - Math.PI / 2; return [270 + r * Math.cos(a), 450 + r * Math.sin(a)]; };
  const R = 186, [x1, y1] = at(from, R), [x2, y2] = at(from + stay, R);
  const arc = `M${x1} ${y1}A${R} ${R} 0 ${stay > 720 ? 1 : 0} 1 ${x2} ${y2}`;
  const ticks = range(96).map((i) => { const [a, b] = at(i * 15, i % 4 ? 226 : 220), [c, e] = at(i * 15, i % 4 ? 232 : 238); return `M${a} ${b}L${c} ${e}`; }).join("");
  const button = (x, y) => `<g transform="translate(${x} ${y})"><circle r="33" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="4"/>${[[-8, -8], [8, -8], [-8, 8], [8, 8]].map(([a, b]) => `<circle cx="${a}" cy="${b}" r="4.5" fill="${INK.cham}"/>`).join("")}</g>`;
  return page("typical", "gach", "cham", art(
    `<path d="${ticks}" stroke="${INK.cham}" stroke-width="4"/>
     <circle cx="270" cy="450" r="${R}" fill="none" stroke="${INK.cham}" stroke-width="46"/>
     <path class="arc" d="${arc}" fill="none" stroke="${INK.moc}" stroke-width="46" pathLength="1" stroke-dasharray="1"/>
     <path class="arc" d="${arc}" fill="none" stroke="${INK.sen}" stroke-width="12" pathLength="1" stroke-dasharray="1"/>
     ${button(x1, y1)}${button(x2, y2)}`) +
    `<h2 class="t h2" style="top:84px">Một ngày đi làm quen thuộc của bạn</h2>
     <div class="t mid" style="top:404px"><span class="h1" style="font-size:42px">${Math.floor(stay / 60)} giờ ${stay % 60} phút</span><br/>ở công ty mỗi ngày</div>
     <div class="t cols" style="top:740px"><div>Thường đến lúc<span class="num" style="font-size:98px;color:${INK.moc}">${esc(d.typical.in)}</span></div><div>Thường về lúc<span class="num" style="font-size:98px;color:${INK.moc}">${esc(d.typical.out)}</span></div></div>`);
}

function percentile(d) {
  const strip = (y, share, colour) => range(520).map((i) => i - 210).map((i) => {
    const mine = i >= 0 && i < share;
    return `<path class="${mine ? "thread" : ""}" style="animation-delay:${0.4 + i * 0.02}s" d="M${34.4 + i * 4.76} ${y}V${y + (mine ? 108 : 70)}" stroke="${mine ? colour : "#D8D5F0"}" stroke-width="3.2"/>`;
  }).join("");
  const means = (share, late) => {
    const beaten = Math.floor(100 - share);
    if (beaten < 1) return late ? "Hầu như ai cũng về trễ hơn bạn." : "Hầu như ai cũng đến sớm hơn bạn.";
    return `Bạn ${late ? "về trễ" : "đến sớm"} hơn ${num(beaten)}% mọi người.`;
  };
  return page("percentile", "moc", "cham", art(strip(446, d.rank.early, INK.gach) + strip(816, d.rank.late, INK.ngoc)) +
    `<h2 class="t h2" style="top:84px">Thứ hạng của bạn trong cả công&nbsp;ty</h2>
     <div class="t" style="top:196px"><b>Đến sớm</b><div class="num" style="font-size:176px;color:${INK.gach}" data-fit="476">Top ${num(d.rank.early)}${PERCENT}</div>${means(d.rank.early, false)}</div>
     <div class="t" style="top:572px"><b>Về trễ</b><div class="num" style="font-size:176px;color:#008566" data-fit="476">Top ${num(d.rank.late)}${PERCENT}</div>${means(d.rank.late, true)}</div>`);
}

function overtime(d) {
  const hours = d.overtime.hours, head = '<h2 class="t h2" style="top:84px">Giờ tăng ca được ghi nhận</h2>';
  if (!hours) {
    const holes = [[-46, -46], [46, -46], [-46, 46], [46, 46]];
    return page("overtime", "sen", "cham", art(
      `<g transform="translate(270 440)"><g class="pop"><circle r="236" fill="${INK.cham}" opacity=".18" cx="10" cy="14"/><circle r="236" fill="${INK.nghe}"/><circle r="186" fill="none" stroke="${INK.cham}" stroke-width="5"/>
       ${holes.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="25" fill="${INK.cham}"/>`).join("")}
       <path class="cross" d="M-46 -46L46 46" pathLength="1"/><path class="cross two" d="M46 -46L-46 46" pathLength="1"/></g></g>`) + head +
      `<div class="t h1" style="top:706px">0 giờ</div>
       <p class="t" style="top:772px">Bạn làm việc rất xuất sắc: chỉ cần 8 tiếng là hoàn thành hết tất cả.</p>`);
  }
  const praise = hours < 40 ? "Đúng lúc cần là có bạn." : hours < 120 ? "Những hôm gấp việc, cả team đã có bạn." : "Một năm rất bền bỉ. 2027 nhớ nghỉ ngơi nhiều hơn nhé!";
  return page("overtime", "sen", "cham", head +
    `<div class="t mid num stack" style="bottom:190px;font-size:440px" data-fit="440" data-count="${hours}">${num(hours)}</div>
     <p class="t" style="top:790px"><b>giờ tăng ca${hours < 8 ? "" : `, bằng ${num(Math.round((hours / 8) * 10) / 10)} ngày làm việc`}.</b><br/>${praise}</p>`);
}

const BUDDY_LINES = [
  "Trùng hợp, hay đã hẹn nhau từ trước?",
  "Lần tới rủ nhau ly cà phê sáng nhé!",
  "Máy chấm công chắc cũng nhớ mặt cả hai.",
];

function buddy(d) {
  const b = d.buddy, title = '<h2 class="t h2" style="top:84px">Người hay chấm công cùng lúc với bạn nhất</h2>';
  const spool = (x, colour) => `<g transform="translate(${x} 0)"><rect x="-62" y="300" width="124" height="22" rx="6" fill="${INK.cham}"/><rect x="-46" y="322" width="92" height="126" fill="${colour}"/>
    <path d="${range(8).map((i) => `M-46 ${332 + i * 15}L46 ${338 + i * 15}`).join("")}" stroke="${INK.cham}" stroke-opacity=".28" stroke-width="3"/><rect x="-62" y="448" width="124" height="22" rx="6" fill="${INK.cham}"/></g>`;
  if (!b) return page("buddy", "nghe", "cham", art(`<path d="M314 440C330 560 210 540 250 640S330 900 270 1500" fill="none" stroke="${INK.gach}" stroke-width="12"/>${spool(270, INK.gach)}`) + title +
    '<div class="t card" style="top:720px"><b>Chưa ai trùng giờ với bạn.</b> Giờ giấc của bạn là độc nhất công&nbsp;ty.</div>');
  // two-ply yarn: strand B is drawn over A, then every other half turn of A is drawn over B again
  const turn = 74, turns = 10, top = 560;
  const half = (i, side) => `M270 ${top + i * turn / 2}q${(i % 2 ? -1 : 1) * side * 44} ${turn / 4} 0 ${turn / 2}`;
  const strand = (side) => range(turns * 2).map((i) => half(i, side)).join("");
  const lineA = `M184 440C184 520 226 520 270 ${top}`, lineB = `M356 440C356 520 314 520 270 ${top}`;
  const rope = (d2, colour) => `<path d="${d2}" fill="none" stroke="${INK.cham}" stroke-width="25" stroke-linecap="round"/><path d="${d2}" fill="none" stroke="${colour}" stroke-width="19" stroke-linecap="round"/>`;
  const tops = range(turns * 2).filter((i) => i % 2).map((i) => half(i, 1)).join("");
  const line = BUDDY_LINES[[...b.name].reduce((sum, c) => sum + c.charCodeAt(0), 0) % BUDDY_LINES.length];
  return page("buddy", "nghe", "cham", art(
    `<defs><clipPath id="wp-ply"><rect class="ply" x="0" y="420" width="540" height="1000"/></clipPath></defs>
     <g clip-path="url(#wp-ply)">${rope(lineA + strand(1), INK.gach)}${rope(lineB + strand(-1), INK.troi)}${rope(tops, INK.gach)}</g>${spool(138, INK.gach)}${spool(402, INK.troi)}`) + title +
    `<div class="t cols names" style="top:236px"><div data-fit="224">${given(d.name)}</div><div data-fit="224">${given(b.name)}</div></div>
     <div class="t card" style="top:720px"><b>Bạn và ${esc(b.name)}</b> ${b.gapIn || b.gapOut ? `thường vào lệch nhau ${num(b.gapIn)} phút, ra lệch nhau ${num(b.gapOut)} phút` : "thường vào và ra cùng một phút"}. ${line}</div>`);
}

/** The closest call: two halves of a zip that meet just in time. */
function closeCall(d) {
  const c = d.closeCall, big = c.seconds < 60 ? [c.seconds, "giây"] : [Math.floor(c.seconds / 60), "phút"];
  const edge = "C70 500 270 540 270 700V1500";
  const teeth = range(46).map((i) => { // points of the same curve, then straight down
    const curve = i < 20, t = i / 20, u = 1 - t;
    const x = curve ? u ** 3 * -60 + 3 * u * u * t * 70 + 3 * u * t * t * 270 + t ** 3 * 270 : 270;
    const y = curve ? u ** 3 * 440 + 3 * u * u * t * 500 + 3 * u * t * t * 540 + t ** 3 * 700 : 700 + (i - 20) * 24;
    const turn = curve ? 34 * u ** 0.6 : 0;
    return [-1, 1].map((side) => { const px = side < 0 ? x : 540 - x; return `<rect x="-13" y="-6" width="26" height="12" rx="3" transform="translate(${px + (curve ? 0 : side * 7)} ${y + (side > 0 && !curve ? 12 : 0)}) rotate(${-side * turn})" fill="${INK.moc}" stroke="${INK.cham}" stroke-width="2.5"/>`; }).join("");
  }).join("");
  return page("close", "troi", "cham", art(
    `<g class="zip"><path d="M-1200 440H-60${edge}H-1200Z" fill="${INK.sen}"/><path transform="matrix(-1 0 0 1 540 0)" d="M-1200 440H-60${edge}H-1200Z" fill="${INK.ngoc}"/>
     <path d="M-1200 462H-74C50 520 248 560 248 712V1500M1740 462H614C490 520 292 560 292 712V1500" fill="none" stroke="${INK.cham}" stroke-width="3" stroke-dasharray="12 8"/>${teeth}
     <g transform="translate(270 700)"><path d="M-34 -34Q0 -52 34 -34L24 40H-24Z" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="4"/><rect x="-15" y="2" width="30" height="104" rx="15" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="4"/><circle cy="82" r="8" fill="${INK.cham}"/></g></g>`) +
    `<h2 class="t h2" style="top:84px">Lần bạn suýt trễ nhất</h2>
     <div class="t row" style="top:136px"><span class="num" style="font-size:210px" data-count="${big[0]}">${big[0]}</span><span class="h1">${big[1]}</span></div>
     <p class="t" style="top:338px"><b>trước giờ vào ca ${esc(c.shift)}.</b><br/>${longDate(c.date)}, lúc ${esc(c.time)}.</p>`);
}

/** The minute that came back most often, on a lô tô sheet. */
function lucky(d) {
  const l = d.lucky, [hour, minute] = l.time.split(":").map(Number), w = 476 / 9, h = 64, top = 474;
  const picks = [[Math.floor(hour / 10), 1, hour], [Math.floor(minute / 10), 4, minute]];
  let cells = "", marks = "";
  for (const r of range(6)) for (const c of range(9)) {
    const x = 32 + c * w, y = top + r * h, pick = picks.find(([pc, pr]) => pc === c && pr === r);
    const value = pick ? pick[2] : c * 10 + ((r * 7 + c * 3) % 10);
    const shown = pick || ((c * 2 + r * 4) % 9 < 5 && !picks.some((p) => p[2] === value));
    cells += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${shown ? INK.moc : INK.sen}" stroke="${INK.cham}" stroke-width="3"/>`;
    if (pick) marks += `<g class="pin" style="animation-delay:${marks ? 1.1 : 0.7}s"><circle cx="${x + w / 2}" cy="${y + h / 2}" r="31" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="4"/><text x="${x + w / 2}" y="${y + h / 2 + 13}" text-anchor="middle" font-size="36" class="big" fill="${INK.cham}">${String(value).padStart(2, "0")}</text></g>`;
    else if (shown) cells += `<text x="${x + w / 2}" y="${y + h / 2 + 11}" text-anchor="middle" font-size="30" class="mark" fill="${INK.cham}">${value}</text>`;
  }
  return page("lucky", "sen", "cham", art(`<rect x="18" y="${top - 14}" width="504" height="${6 * h + 28}" fill="${INK.cham}"/>${cells}${marks}`) +
    `<h2 class="t h2" style="top:84px">Phút may mắn của bạn</h2>
     <div class="t num rise" style="top:142px;font-size:220px;color:${INK.moc}" data-fit="476">${esc(l.time)}</div>
     <p class="t" style="top:352px">Bạn đã bấm vân tay vào đúng phút này <b>${num(l.times)} lần</b> trong năm.</p>`);
}

/** Monday to Friday as socks on a line: the longer the sock, the earlier the arrival. */
function weekdays(d) {
  const names = ["Hai", "Ba", "Tư", "Năm", "Sáu"], at = d.weekdays.map(minutes), first = Math.min(...at), last = Math.max(...at);
  const best = at.indexOf(first), worst = at.indexOf(last), colours = ["gach", "ngoc", "sen", "troi", "moc"];
  const socks = at.map((m, i) => {
    const L = 90 + 190 * (last === first ? 1 : (last - m) / (last - first)), x = 34 + i * 98;
    const shape = `M0 0H52V${L}Q52 ${L + 10} 64 ${L + 16}Q90 ${L + 28} 88 ${L + 48}Q86 ${L + 66} 66 ${L + 66}H32Q0 ${L + 66} 0 ${L + 32}Z`;
    const bands = range(8).map((k) => `<rect x="-5" y="${44 + k * 34}" width="100" height="15" fill="${INK.cham}" opacity=".9"/>`).join("");
    return `<g transform="translate(${x} 474)"><g class="shirt" style="animation-delay:${0.2 + i * 0.08}s"><clipPath id="wp-sock${i}"><path d="${shape}"/></clipPath><path d="${shape}" fill="${INK[colours[i]]}"/><g clip-path="url(#wp-sock${i})">${bands}<rect x="-5" width="70" height="26" fill="${INK.moc}"/><circle cx="84" cy="${L + 56}" r="28" fill="${INK.moc}"/></g><path d="${shape}" fill="none" stroke="${INK.cham}" stroke-width="4" stroke-linejoin="round"/><rect x="18" y="-14" width="14" height="30" rx="4" fill="${INK.gach}" stroke="${INK.cham}" stroke-width="3"/></g></g>
      <text x="${x + 27}" y="424" text-anchor="middle" font-size="25" class="mark" fill="${INK.cham}">${i === best || i === worst ? esc(d.weekdays[i]) : ""}</text><text x="${x + 27}" y="450" text-anchor="middle" font-size="22" class="mark" fill="${INK.cham}">Thứ ${names[i]}</text>`;
  }).join("");
  return page("weekdays", "nghe", "cham", art(`<path d="M-1200 474H1740" stroke="${INK.cham}" stroke-width="5"/>${socks}`) +
    `<h2 class="t h2" style="top:84px">Trong tuần, bạn đến sớm nhất vào</h2>
     <div class="t num rise" style="top:184px;font-size:150px" data-fit="476">Thứ ${names[best]}</div>
     <p class="t" style="top:322px">Còn trễ nhất là thứ ${names[worst]}.</p>
     <p class="t" style="top:872px">Tất càng dài, bạn đến càng sớm.</p>`);
}

/** Who is the most diligent of the team? Asked right before the page that names them. `live` = still to be answered; the saved picture shows the answer. */
function quiz(d, live) {
  const answer = d.team.best.full.name, names = [answer, ...d.quiz].sort((a, b) => a.localeCompare(b, "vi")), right = names.indexOf(answer);
  return page("quiz", "gach", "cham", art(`<defs>${houndstooth("wp-hound4", INK.cham, INK.troi, 6)}</defs>${stitched("?", 334, 430, 400, "url(#wp-hound4)", INK.moc, 'class="drop"')}`) +
    `<h2 class="t h1" style="top:84px;right:auto;width:310px;font-size:66px">Đố bạn: ai chuyên cần nhất team?</h2>
     <div class="t picks" style="top:540px" data-right="${right}">${names.map((name, i) => { const label = `<span data-fit="420">${esc(name)}</span>`; return live ? `<button data-pick="${i}">${label}</button>` : `<div class="${i === right ? "yes" : ""}">${label}</div>`; }).join("")}</div>
     <p class="t verdict" style="top:850px" role="status">${live ? "Bấm chọn một người." : `Đáp án: ${esc(answer)}.`}</p>`);
}

const DAY_KINDS = { f: ["Đủ công", "ngoc"], s: ["Thiếu giờ", "nghe"], m: ["Thiếu vân tay", "gach"], l: ["Nghỉ phép", "troi"], h: ["Nghỉ lễ", "sen"], o: ["Ngày nghỉ", "nhat"] };

/** All days of the year as one cloth: a row = a week, a column = a weekday. Nobody else has the same. */
function yearCloth(d) {
  const first = (asDate(`${d.year}-01-01`).getDay() + 6) % 7, x0 = 78, w = 430 / 7, h = 11.4, top = 188;
  const weeks = {}, months = {};
  [...d.days].forEach((kind, i) => {
    const slot = first + i, row = Math.floor(slot / 7), date = new Date(d.year, 0, 1 + i);
    if (date.getDate() === 1) months[row + (slot % 7 ? 1 : 0)] = date.getMonth() + 1;
    if (DAY_KINDS[kind]) (weeks[row] ||= []).push(`<rect x="${x0 + (slot % 7) * w}" y="${top + row * h}" width="${w + 0.5}" height="${h + 0.5}" fill="${INK[DAY_KINDS[kind][1]]}"/>`);
  });
  const count = (kind) => [...d.days].filter((k) => k === kind).length;
  const bottom = top + 53 * h;
  return page("cloth", "cham", "moc", art(
    `<defs>${cloth("wp-thread", 5.7, 2, plain, () => "#1D1A6B", () => "#FFFFFF")}</defs>${Object.entries(weeks).map(([row, cells]) => `<g class="week" style="animation-delay:${0.2 + row * 0.035}s">${cells.join("")}</g>`).join("")}
     <rect class="week" style="animation-delay:.2s" x="${x0}" y="${top}" width="430" height="${53 * h}" fill="url(#wp-thread)" opacity=".2"/>
     <path d="${range(36).map((i) => `M${x0 + 6 + i * 12} ${bottom}v20M${x0 + 6 + i * 12} ${top}v-14`).join("")}" stroke="${INK.moc}" stroke-width="3"/>
     ${Object.entries(months).map(([row, m]) => `<text x="${x0 - 12}" y="${top + row * h + 14}" text-anchor="end" font-size="22" class="mark" fill="${INK.moc}">T${m}</text>`).join("")}`) +
    `<h2 class="t h2" style="top:76px">Tấm vải 2026 của riêng&nbsp;bạn</h2>
     <ul class="t legend" style="top:828px">${Object.entries(DAY_KINDS).filter(([k]) => count(k)).map(([k, [label, c]]) => `<li><i style="background:${INK[c]}"></i>${label} <b>${num(count(k))}</b></li>`).join("")}</ul>
     <p class="t" style="top:902px;font-size:20px;white-space:nowrap">Mỗi hàng là một tuần, từ thứ Hai đến Chủ nhật.</p>`);
}

// Who you are at the machine. The backend picks the key; `days` = how many days showed it.
const eyes = (x, y, r) => `<circle cx="${-x}" cy="${y}" r="${r}" fill="${INK.cham}"/><circle cx="${x}" cy="${y}" r="${r}" fill="${INK.cham}"/>`;
const cheeks = (x, y) => `<circle cx="${-x}" cy="${y}" r="15" fill="${INK.sen}"/><circle cx="${x}" cy="${y}" r="15" fill="${INK.sen}"/>`;
const smile = (y) => `<path d="M-22 ${y}Q0 ${y + 24} 22 ${y}" fill="none" stroke="${INK.cham}" stroke-width="7" stroke-linecap="round"/>`;
const PERSONAS = {
  ga: { name: "Gà Gáy Sớm", bg: "nghe", why: (n) => `${n} ngày bạn có mặt trước giờ làm từ 15 phút trở lên.`,
    face: `<g fill="${INK.gach}"><circle cx="-42" cy="-98" r="32"/><circle cy="-116" r="38"/><circle cx="42" cy="-98" r="32"/></g><circle cy="6" r="108" fill="${INK.moc}"/><g fill="${INK.gach}"><ellipse cx="-15" cy="74" rx="17" ry="30"/><ellipse cx="15" cy="74" rx="17" ry="30"/></g><path d="M-34 24L0 -4L34 24L0 60Z" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="5" stroke-linejoin="round"/><path d="M-34 24H34" stroke="${INK.cham}" stroke-width="5"/>${eyes(50, -14, 14)}${cheeks(76, 26)}` },
  cu: { name: "Cú Đêm", bg: "cham", why: (n) => `${n} ngày bạn về sau giờ tan làm từ 30 phút trở lên.`,
    face: `<path d="M-118 -124L-52 -88Q0 -104 52 -88L118 -124V28Q118 128 0 128T-118 28Z" fill="${INK.gach}"/><path d="${range(3).map((r) => range(4 - r).map((i) => `M${(i - (3 - r) / 2) * 38 - 14} ${62 + r * 20}q14 18 28 0`).join("")).join("")}" fill="none" stroke="${INK.nghe}" stroke-width="7" stroke-linecap="round"/><g fill="${INK.moc}" stroke="${INK.nghe}" stroke-width="12"><circle cx="-50" cy="-16" r="46"/><circle cx="50" cy="-16" r="46"/></g>${eyes(44, -14, 24)}<path d="M-16 14H16L0 44Z" fill="${INK.nghe}"/>` },
  dongho: { name: "Đồng Hồ Sống", bg: "troi", why: (n) => `${n} ngày bạn đến gần như cùng một giờ, lệch chưa tới 5 phút.`,
    face: `<g fill="${INK.cham}"><path d="M-70 92L-96 136H-68L-44 104ZM70 92L96 136H68L44 104Z"/><circle cx="-74" cy="-98" r="38"/><circle cx="74" cy="-98" r="38"/></g><circle r="114" fill="${INK.gach}"/><circle r="90" fill="${INK.moc}"/><path d="${range(12).map((i) => { const a = (i * Math.PI) / 6; return `M${76 * Math.cos(a)} ${76 * Math.sin(a)}L${84 * Math.cos(a)} ${84 * Math.sin(a)}`; }).join("")}" stroke="${INK.cham}" stroke-width="6"/><path d="M0 -4V-60M0 -4L34 -26" stroke="${INK.cham}" stroke-width="9" stroke-linecap="round"/>${eyes(34, 8, 11)}${cheeks(56, 30)}${smile(28)}` },
  tho: { name: "Thỏ Nước Rút", bg: "ngoc", why: (n) => `${n} ngày bạn vào làm trong 5 phút cuối trước giờ.`,
    face: `<g transform="rotate(-12 -44 -60)"><ellipse cx="-46" cy="-110" rx="28" ry="72" fill="${INK.moc}"/><ellipse cx="-46" cy="-106" rx="13" ry="50" fill="${INK.sen}"/></g><g transform="rotate(16 44 -60)"><ellipse cx="46" cy="-110" rx="28" ry="72" fill="${INK.moc}"/><ellipse cx="46" cy="-106" rx="13" ry="50" fill="${INK.sen}"/></g><circle cy="28" r="100" fill="${INK.moc}"/><path d="M-97 4Q0 -34 97 4V-24Q0 -66 -97 -24Z" fill="${INK.gach}"/><path d="M92 -12L148 -36L134 -4L152 20Z" fill="${INK.gach}"/>${eyes(42, 24, 14)}${cheeks(68, 56)}<path d="M-13 46H13L0 62Z" fill="${INK.gach}"/><path d="M-14 72H14V98H-14ZM0 72V98" fill="${INK.moc}" stroke="${INK.cham}" stroke-width="5"/>` },
  ong: { name: "Ong Chăm Chỉ", bg: "sen", why: (n) => `${n} ngày bạn làm nhiều giờ hơn một ca.`,
    face: `<g fill="${INK.troi}" stroke="${INK.cham}" stroke-width="5"><ellipse cx="-104" cy="-44" rx="58" ry="38" transform="rotate(28 -104 -44)"/><ellipse cx="104" cy="-44" rx="58" ry="38" transform="rotate(-28 104 -44)"/></g><path d="M-36 -96Q-44 -138 -72 -140M36 -96Q44 -138 72 -140" fill="none" stroke="${INK.cham}" stroke-width="8" stroke-linecap="round"/><circle cx="-74" cy="-140" r="13" fill="${INK.cham}"/><circle cx="74" cy="-140" r="13" fill="${INK.cham}"/><clipPath id="wp-bee"><ellipse cy="14" rx="100" ry="116"/></clipPath><g clip-path="url(#wp-bee)"><rect x="-120" y="-110" width="240" height="250" fill="${INK.nghe}"/><path d="M-120 62H120M-120 106H120" stroke="${INK.cham}" stroke-width="22"/></g>${eyes(40, -28, 15)}${cheeks(66, 4)}${smile(4)}` },
  meo: { name: "Mèo Cân Bằng", bg: "gach", why: (n) => `${n} ngày bạn đủ công và về đúng giờ.`,
    face: `<path d="M-112 -126L-46 -84Q0 -96 46 -84L112 -126V20Q112 118 0 118T-112 20Z" fill="${INK.nghe}"/><path d="M-94 -92L-62 -72L-92 -46ZM94 -92L62 -72L92 -46Z" fill="${INK.sen}"/><path d="M-14 -88V-54M14 -88V-54M0 -90V-46" stroke="${INK.cham}" stroke-width="8" stroke-linecap="round"/><path d="M-72 2Q-48 22 -24 2M24 2Q48 22 72 2" fill="none" stroke="${INK.cham}" stroke-width="9" stroke-linecap="round"/>${cheeks(74, 38)}<path d="M-12 32H12L0 46Z" fill="${INK.gach}"/><path d="M-24 56Q-12 70 0 54Q12 70 24 56" fill="none" stroke="${INK.cham}" stroke-width="7" stroke-linecap="round"/><path d="M-82 54L-140 46M-82 68L-136 78M82 54L140 46M82 68L136 78" stroke="${INK.cham}" stroke-width="5" stroke-linecap="round"/>` },
};
const personaFace = (key) => `<svg viewBox="-170 -200 340 360" aria-hidden="true">${PERSONAS[key].face}</svg>`;

/** A card that turns over. The back only exists while playing. */
function persona(d, live) {
  const p = PERSONAS[d.persona.key];
  return page("persona", "sen", "cham", art(`<defs>${houndstooth("wp-hound5", INK.cham, INK.nghe, 7)}</defs>`) +
    `<h2 class="t h2" style="top:84px">Nếu là một nhân vật, bạn là</h2>
     <div class="flip">${live ? '<div class="face rear"><svg><rect width="100%" height="100%" fill="url(#wp-hound5)"/></svg></div>' : ""}
       <div class="face front"><div class="pic" style="background:${INK[p.bg]}">${personaFace(d.persona.key)}</div><strong data-fit="340">${p.name}</strong><p>${p.why(num(d.persona.days))}</p></div></div>`);
}

// ---------------------------------------------------------------- 2. team

const placeRow = (top, label, rank, total, size, colour = "inherit") =>
  `<div class="t row between place" style="top:${top}px"><span><b>${label}</b><br/>trong ${total}</span><span class="num" style="font-size:${size}px;color:${colour}" data-fit="310">Đứng thứ ${num(rank)}</span></div>`;

function teamRank(d) {
  const t = d.team, rows = [["Đến sớm", t.rank.early, "nghe"], ["Chuyên cần", t.rank.full, "sen"], ["Về trễ", t.rank.late, "troi"]];
  const x = (r) => 32 + ((r - 1) / Math.max(1, t.teams - 1)) * 476, gap = 476 / Math.max(1, t.teams - 1), step = t.teams > 60 ? 20 : t.teams > 14 ? 10 : 1;
  const tape = ([, rank, colour], i) => {
    const y = 370 + i * 224;
    const ticks = range(Math.ceil(2400 / gap)).map((k) => k - Math.floor(960 / gap)).map((k) => `M${32 + k * gap} ${y}v${(k + 1) % 5 ? 16 : 28}`).join("");
    const marks = range(t.teams).map((k) => k + 1).filter((k) => k === 1 || (k % step === 0 && k !== rank)).filter((k) => Math.abs(x(k) - x(rank)) > 26 && (k === 1 || x(k) - 32 > 30));
    return `<g class="tape" style="animation-delay:${i * 0.15}s"><rect x="-1000" y="${y}" width="2540" height="84" fill="${INK[colour]}"/><path d="${ticks}" stroke="${INK.cham}" stroke-width="2.5"/>
      ${marks.map((k) => `<text x="${x(k)}" y="${y + 66}" text-anchor="middle" font-size="26" class="mark" fill="${INK.cham}">${k}</text>`).join("")}</g>
      <g class="pin" style="animation-delay:${0.6 + i * 0.15}s"><path d="M${x(rank)} ${y - 6}V${y + 50}" stroke="${INK.gach}" stroke-width="7"/><circle cx="${x(rank)}" cy="${y + 58}" r="25" fill="${INK.gach}" stroke="${INK.moc}" stroke-width="5"/><text x="${x(rank)}" y="${y + 67}" text-anchor="middle" font-size="26" class="mark" fill="${INK.moc}">${rank}</text></g>`;
  };
  return page("teamrank", "cham", "moc", art(rows.map(tape).join("")) +
    `<h2 class="t h2" style="top:84px">${esc(t.name)} so với ${num(t.teams - 1)} team khác</h2>` +
    rows.map(([label, rank, colour], i) => placeRow(282 + i * 224, label, rank, `${num(t.teams)} team`, 72, INK[colour])).join(""));
}

function awards(d) {
  const b = d.team.best;
  const tags = [["Chuyên cần nhất", b.full, "nghe", "đủ công"], ["Đến sớm nhất", b.early, "gach", "thường đến"], ["Về trễ nhất", b.late, "cham", "thường về"], ["Siêng năng nhất", b.hard, "sen", "đã làm"], ["Lười nhất (vẫn thương)", b.lazy, "troi", "mỗi ngày"]];
  return page("awards", "ngoc", "cham", art(`<defs>${knit("wp-knit", INK.ngoc, "#00A680", 2.2)}</defs><rect x="-1000" y="-400" width="2540" height="1800" fill="url(#wp-knit)"/>`) +
    `<h2 class="t h2" style="top:84px">Những gương&nbsp;mặt của team</h2>
     <div class="t tags" style="top:204px">${tags.map(([label, who, colour, unit], i) => `<div class="tag" style="--edge:${INK[colour]};--tilt:${[-1.6, 1.2, -0.8, 1.7, -1.3][i]}deg;animation-delay:${0.15 + i * 0.16}s"><div><span>${label}</span><strong data-fit="${who.value.length > 8 ? 236 : 262}">${who.me ? "Chính là bạn!" : tagName(who.name)}</strong></div><em>${esc(who.value)}<small>${unit}</small></em></div>`).join("")}</div>`);
}

function meInTeam(d) {
  const t = d.team, rows = [["Đến sớm", t.me.early], ["Chuyên cần", t.me.full], ["Nhiều giờ làm", t.me.hours]];
  const shirt = "M-22 -30L-9 -36Q0 -27 9 -36L22 -30L38 -12L26 -1L21 -7V34H-21V-7L-26 -1L-38 -12Z";
  const gap = 476 / t.size, scale = Math.min(1, gap / 62);
  const line = ([, rank], row) => {
    const y = 302 + row * 224, sag = (px) => 34 * (1 - ((px - 270) / 270) ** 2);
    return `<path d="M-1000 ${y - 200}Q-300 ${y + 40} 0 ${y}Q270 ${y + 68} 540 ${y}Q840 ${y + 40} 1540 ${y - 200}" fill="none" stroke="${INK.cham}" stroke-width="4"/>` +
      range(t.size).map((i) => {
        const mine = i + 1 === rank, k = mine ? 1.25 : scale, edge = mine ? 40 * k : 0;
        const px = Math.min(536 - edge, Math.max(4 + edge, 32 + gap * (i + 0.5)));
        return { mine, svg: `<g transform="translate(${px} ${y + sag(px)}) scale(${k})"><g class="shirt" style="animation-delay:${0.2 + row * 0.12 + i * 0.05}s"><path transform="translate(0 32)" d="${shirt}" fill="${mine ? INK.gach : INK.moc}" stroke="${INK.cham}" stroke-width="${3 / k}" stroke-linejoin="round"/>${mine ? `<text y="52" text-anchor="middle" font-size="30" class="mark" fill="${INK.moc}">${rank}</text>` : ""}</g></g>` };
      }).sort((a, b) => a.mine - b.mine).map((s) => s.svg).join("");
  };
  return page("me", "troi", "cham", art(`<path d="M-16 270V1600M556 270V1600" stroke="${INK.cham}" stroke-width="14"/>` + rows.map(line).join("")) +
    `<h2 class="t h2" style="top:84px">Bạn đứng thứ mấy trong team?</h2>` +
    rows.map(([label, rank], i) => placeRow(192 + i * 224, label, rank, `${num(t.size)} người`, 66)).join("") +
    '<p class="t" style="top:896px;font-size:21px;white-space:nowrap">Áo ngoài cùng bên trái là người đứng thứ 1.</p>');
}

// ---------------------------------------------------------------- 3. company

function companyHours(d) {
  const groups = num(Math.round(d.company.hours)).split("."), size = groups.length > 2 ? 324 : 420, step = size * 0.735;
  const top = 96 + size * 0.72;
  const fills = ["url(#wp-herring)", INK.moc, INK.nghe];
  return page("hours", "gach", "cham", art(
    `<defs>${herringbone("wp-herring", INK.cham, INK.troi, 4)}</defs>` +
    groups.map((g, i) => `<g class="drop" style="animation-delay:${0.15 + i * 0.22}s"><text x="26" y="${top + i * step}" font-size="${size}" class="big" fill="${fills[(i + 3 - groups.length + 3) % 3]}" ${g.length === 3 ? 'textLength="488" lengthAdjust="spacingAndGlyphs"' : ""}>${g}</text></g>`).join("")) +
    `<h2 class="t h2" style="top:92px;left:${groups[0].length === 1 ? 214 : groups[0].length === 2 ? 350 : 32}px">Cả công&nbsp;ty đã cùng làm việc</h2>
     <p class="t" style="top:824px"><b>${num(d.company.hours)} giờ.</b><br/>Một người làm không nghỉ sẽ mất <b>${num(Math.round(d.company.hours / 8766))} năm</b>.</p>`);
}

function holidays(d) {
  const n = d.holidays.days, perRow = 4, rows = Math.ceil(n / perRow), colours = ["nghe", "gach", "moc", "ngoc", "cham"];
  const h = Math.min(120, 330 / rows), flags = range(rows).map((r) => {
    const count = r === rows - 1 ? n - r * perRow : perRow, y = 214 + r * (h + 12), w = 119;
    return `<path d="M-1000 ${y - 120}Q-260 ${y + 20} 32 ${y}H508Q800 ${y + 20} 1540 ${y - 120}" fill="none" stroke="${INK.cham}" stroke-width="4"/>` +
      range(count).map((i) => `<path class="flag" style="animation-delay:${0.2 + (r * perRow + i) * 0.07}s" d="M${32 + i * w + 5} ${y}h${w - 10}L${32 + i * w + w / 2} ${y + h - 8}Z" fill="${INK[colours[(r * perRow + i) % colours.length]]}"/>`).join("");
  }).join("");
  return page("holidays", "sen", "cham", art(flags) +
    `<h2 class="t h2" style="top:84px">Cả công&nbsp;ty cùng nghỉ lễ</h2>
     <div class="t row" style="top:548px"><span class="num" style="font-size:190px" data-count="${n}">${num(n)}</span><span class="h1">ngày</span></div>
     <ul class="t list" style="top:734px">${d.holidays.list.map((x) => `<li><span>${esc(x.name)}</span><b>${num(x.days)} ngày</b></li>`).join("")}</ul>`);
}

function wish() {
  const burst = (x, y, r, colour, delay) => `<g transform="translate(${x} ${y})"><g class="burst" style="animation-delay:${delay}s">${range(16).map((i) => `<path transform="rotate(${i * 22.5})" d="M0 ${-r * 0.24}V${-r * (i % 2 ? 0.72 : 1)}" stroke="${INK[colour]}" stroke-width="${r * 0.055}" stroke-dasharray="${r * 0.13} ${r * 0.07}"/>`).join("")}</g></g>`;
  return page("wish", "cham", "moc", art(
    `<defs>${houndstooth("wp-hound2", INK.gach, INK.nghe, 6)}</defs>` +
    burst(120, 250, 120, "sen", 0.7) + burst(420, 200, 150, "nghe", 0.9) + burst(270, 356, 84, "troi", 1.1) +
    burst(-190, 330, 170, "gach", 1.0) + burst(730, 380, 180, "ngoc", 1.2) + burst(-480, 180, 130, "nghe", 1.3) + burst(1040, 190, 140, "sen", 1.4) +
    `<g class="drop"><text x="26" y="742" font-size="272" class="big" textLength="488" lengthAdjust="spacingAndGlyphs" fill="url(#wp-hound2)" stroke="${INK.moc}" stroke-width="8" paint-order="stroke" stroke-linejoin="round">2027</text></g>`) +
    `<p class="t" style="top:456px">Cảm ơn bạn vì một&nbsp;năm 2026 vất&nbsp;vả.</p>
     <p class="t h1" style="top:780px;font-size:54px">Chúc bạn một năm<br/>thành công rực rỡ!</p>`);
}

function summary(d) {
  const patch = (style, label, value, fit) => `<div class="patch" style="${style}"><span>${label}</span><b data-fit="${fit}">${value}</b></div>`;
  const c = (bg, fg, area) => `--bg:${INK[bg]};--fg:${INK[fg]};grid-area:${area}`;
  return page("summary", "moc", "cham", art(
    `<defs>${gingham("wp-gingham2", INK.sen, INK.moc, 6)}</defs><rect x="352" y="172" width="156" height="152" fill="url(#wp-gingham2)"/>`) +
    `<h2 class="t h1" style="top:80px" data-fit="476">2026 của ${given(d.name)}</h2>
     <div class="t quilt" style="top:172px">` +
    (d.persona ? `<div class="patch" style="${c(PERSONAS[d.persona.key].bg, PERSONAS[d.persona.key].bg === "cham" ? "moc" : "cham", "3/1/4/2")}">${personaFace(d.persona.key)}</div>` : "") +
    patch(c("nghe", "cham", "1/1/2/3"), "Đến sớm nhất", esc(d.earliest.time), 270) +
    patch(c("cham", "nghe", "2/1/3/3"), "Về muộn nhất", esc(d.latest.time), 270) +
    patch(c("ngoc", "cham", "2/3/3/4"), "Chuỗi đủ công", d.streak ? `${num(d.streak.days)} ngày` : "0 ngày", 124) +
    patch(c("sen", "cham", "3/2/4/3"), "Tăng ca", `${num(d.overtime.hours)} giờ`, 124) +
    patch(c("gach", "moc", "3/3/4/4"), "Đến sớm", `Top ${num(d.rank.early)}${PERCENT}`, 124) +
    patch(c("troi", "cham", "4/1/5/3"), "Thường đến và về", `${esc(d.typical.in)} đến ${esc(d.typical.out)}`, 270) +
    patch(c("nghe", "cham", "4/3/5/4"), "Chấm cùng lúc", d.buddy ? given(d.buddy.name) : "Chưa ai", 124) +
    `</div><p class="t between row" style="top:834px"><b>Wrapped đi làm 2026</b><span>Thành Công</span></p>`);
}

// chapter = the groups of the progress bar; when = the page is left out for people without that data
const WRAPPED_PAGES = [
  { key: "mo-dau", title: "Mở đầu", chapter: 0, draw: cover },
  { key: "som-nhat", title: "Sớm nhất", chapter: 1, draw: earliest },
  { key: "muon-nhat", title: "Muộn nhất", chapter: 1, draw: latest },
  { key: "sat-gio", title: "Sát giờ nhất", chapter: 1, draw: closeCall, when: (d) => d.closeCall },
  { key: "gio-quen-thuoc", title: "Giờ quen thuộc", chapter: 1, draw: typical },
  { key: "phut-may-man", title: "Phút may mắn", chapter: 1, draw: lucky, when: (d) => d.lucky },
  { key: "ngay-trong-tuan", title: "Ngày trong tuần", chapter: 1, draw: weekdays, when: (d) => new Set(d.weekdays).size > 1 },
  { key: "chuyen-can", title: "Chuyên cần", chapter: 1, draw: streak, when: (d) => d.streak },
  { key: "nghi-phep", title: "Nghỉ phép", chapter: 1, draw: leave },
  { key: "thu-hang", title: "Thứ hạng", chapter: 1, draw: percentile },
  { key: "tang-ca", title: "Tăng ca", chapter: 1, draw: overtime },
  { key: "ban-cham-cong", title: "Bạn chấm công", chapter: 1, draw: buddy },
  { key: "tam-vai", title: "Tấm vải của bạn", chapter: 1, draw: yearCloth },
  { key: "nhan-vat", title: "Nhân vật", chapter: 1, draw: persona, when: (d) => d.persona },
  { key: "hang-cua-team", title: "Hạng của team", chapter: 2, draw: teamRank, when: (d) => d.team && d.team.teams > 1 },
  { key: "do-vui", title: "Đố vui", chapter: 2, draw: quiz, when: (d) => d.team && d.quiz },
  { key: "guong-mat", title: "Gương mặt", chapter: 2, draw: awards, when: (d) => d.team },
  { key: "ban-trong-team", title: "Bạn trong team", chapter: 2, draw: meInTeam, when: (d) => d.team },
  { key: "gio-lam-cong-ty", title: "Giờ làm công ty", chapter: 3, draw: companyHours },
  { key: "nghi-le", title: "Nghỉ lễ", chapter: 3, draw: holidays, when: (d) => d.holidays },
  { key: "loi-chuc", title: "Lời chúc", chapter: 4, draw: wish },
  { key: "tong-ket", title: "Tổng kết", chapter: 4, draw: summary },
];
