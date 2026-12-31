// The storyteller and the order of everything.
//
// Narration ("story: true") is always the same place: plain white cloth and ONE red thread that enters on the left and
// leaves on the right at the same height, so it runs on from page to page (sợi chỉ đỏ). It is never saved as a picture.

const TAU = Math.PI * 2;
/** A thread that curls `turns` times between the two edges. */
const curl = (turns, wide, high) => "M0 700" + range(200).map((i) => {
  const t = (i + 1) / 200, swell = Math.sin(Math.PI * t) ** 0.8, a = TAU * turns * t;
  return `L${(540 * t + swell * wide * Math.sin(a)).toFixed(1)} ${(700 - swell * (high * (1 - Math.cos(a)) / 1.4 - high * 0.4)).toFixed(1)}`;
}).join("");
/** Wound up to the middle and out again on the other side, like a coil of rope. */
const wound = (turns, r) => `M0 700C50 700 ${270 - r} ${700 - r * 0.7} ${270 - r} 700` + range(481).map((i) => {
  const s = i / 240 - 1, a = TAU * turns * Math.abs(s);
  return `L${(270 + s * r * Math.cos(a)).toFixed(1)} ${(700 + s * r * Math.sin(a)).toFixed(1)}`;
}).join("") + `C${270 + r} ${700 + r * 0.7} 490 700 540 700`;
const THREADS = {
  loops: curl(4, 62, 80),
  wave: curl(2, 20, 90),
  coil: curl(8, 46, 96),
  spiral: wound(3, 158),
  circle: "M0 700C140 700 180 830 270 830A130 130 0 1 0 269 830C360 830 400 700 540 700",
  heart: "M0 700C120 700 215 880 270 850C180 770 118 700 118 630C118 545 230 530 270 620C310 530 422 545 422 630C422 700 360 770 270 850C325 880 420 700 540 700",
  one: "M0 700C70 700 120 650 180 590L282 490V850H185H380C460 850 460 700 540 700",
  two: "M0 700C70 700 100 640 140 575C185 480 390 480 390 600C390 700 190 760 165 850H390C450 850 460 700 540 700",
  three: "M0 700C60 700 90 540 180 505C290 460 400 520 355 605C335 640 300 655 255 655C340 650 410 690 390 755C365 838 215 842 165 776C130 895 450 905 540 700",
};

const words = (text, from) => text.split(" ").map((word, i) => `<span style="animation-delay:${(from + i * 0.07).toFixed(2)}s">${word}</span>`).join(" ");

/** `big` is said first, `small` follows. Both are HTML that is already escaped; keep words that belong together with &nbsp; */
function tell(thread, big, small, tap = "Bấm để tiếp tục") {
  const later = 0.3 + big.split(" ").length * 0.07 + 0.25;
  return page("tell", "moc", "cham", art(
    `<path d="M-1600 700H0M540 700H2140" stroke="${INK.gach}" stroke-width="13"/><path class="arc" d="${THREADS[thread]}" fill="none" stroke="${INK.gach}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1"/>
     <path class="arc" d="${THREADS[thread]}" fill="none" stroke="${INK.sen}" stroke-width="3" stroke-linejoin="round" pathLength="1" stroke-dasharray="1"/>`) +
    `<div class="t say" style="top:96px"><p class="big-say">${words(big, 0.25)}</p>${small ? `<p>${words(small, later)}</p>` : ""}</div><p class="t tap">${tap}</p>`);
}

/** A question of the storyteller. `live` is always true here: narration is never drawn as a picture. */
function ask(question, options, right, hit, miss) {
  return page("ask", "moc", "cham", art(`<defs>${houndstooth("wp-hound4", INK.gach, INK.nghe, 6)}</defs><path d="M-1600 700H2140" stroke="${INK.gach}" stroke-width="13"/>${stitched("?", 350, 390, 360, "url(#wp-hound4)", INK.moc, 'class="drop"')}`) +
    `<h2 class="t big-say" style="top:96px;right:auto;width:330px">${question}</h2>
     <div class="t picks" style="top:500px" data-right="${right}" data-hit="${esc(hit)}" data-miss="${esc(miss)}">${options.map((text, i) => `<button data-pick="${i}"><span data-fit="420">${esc(text)}</span></button>`).join("")}</div>
     <p class="t verdict" style="top:830px" role="status">Bấm chọn một câu trả lời.</p>`);
}

const askRank = (d) => {
  const beaten = Math.max(0, 100 - d.rank.early), right = beaten < 34 ? 0 : beaten < 67 ? 1 : 2;
  return ask("Đố bạn: bạn đến sớm hơn bao nhiêu người?", ["Dưới một phần ba", "Khoảng một nửa", "Trên hai phần ba"], right, "Chuẩn luôn! Bấm tiếp để xem con số.", "Chưa đúng rồi. Bấm tiếp để xem con số.");
};
const askTeam = (d) => {
  const answer = d.team.best.full.name, names = [answer, ...d.quiz].sort((a, b) => a.localeCompare(b, "vi"));
  return ask("Đố bạn: ai chuyên cần nhất team?", names, names.indexOf(answer), "Đúng rồi! Bấm tiếp để xem cả team.", `Chưa đúng, là ${answer}. Bấm tiếp để xem cả team.`);
};
const askPrints = (d) => {
  const n = d.company.punches, options = [n / 6, n, n * 4].map((x) => num(Math.round(x / 1000) * 1000 || Math.round(x)));
  return ask("Đố bạn: cả năm, máy chấm công nhận bao nhiêu dấu vân tay?", options, 1, "Đúng rồi! Bấm tiếp để xem.", `Chưa đúng, khoảng ${options[1]}. Bấm tiếp để xem.`);
};

// ---------------------------------------------------------------- new pages: personal

const wholeYear = (d) => d.company.since <= `${d.year}-01-10`; // else the files start later than January

/** A tear-off calendar (lịch bloc) opened on the first day. */
function start(d) {
  const s = d.start, day = asDate(s.date), joined = s.type === "joined", days = num(d.workedDays);
  const [share, what] = [[d.rank.early, "đến sớm nhất"], [d.rank.full, "chuyên cần nhất"], [d.rank.late, "về trễ nhất"]].sort((a, b) => a[0] - b[0])[0];
  const praise = s.place <= s.of * 0.15 ? "Khởi đầu năng nổ quá, thật đáng ngưỡng mộ!" : s.place <= s.of * 0.5 ? "Cảm ơn bạn đã khởi đầu thật nhiệt tình!" : "Cảm ơn bạn đã có mặt ngay từ những ngày đầu!";
  const text = joined
    ? `<p class="t" style="top:636px">${share <= 50 ? `Chỉ cần ${days} ngày đi làm, bạn đã lọt` : `Mới ${days} ngày đi làm thôi,`}</p><p class="t h1" style="top:${share <= 50 ? 684 : 684}px">${share <= 50 ? `Top ${num(share)}${PERCENT} người ${what} công&nbsp;ty` : "mà đã có bao nhiêu chuyện để kể"}</p><p class="t" style="top:836px">${share <= 50 ? "Hoà nhịp nhanh thật đấy!" : "Rất vui vì có bạn!"}</p>`
    : `<p class="t" style="top:636px">Bạn chấm công lúc <b>${esc(s.time)}</b> và</p><p class="t h1" style="top:678px;font-size:68px" data-fit="476">đứng thứ ${num(s.place)}</p><p class="t" style="top:764px">trong ${num(s.of)} người đi làm hôm đó.<br/><b>${praise}</b></p>`;
  return page("start", "troi", "cham", art(
    `<g transform="rotate(-3 270 400)"><rect x="112" y="214" width="336" height="388" fill="${INK.nhat}"/><rect x="104" y="206" width="336" height="388" fill="${INK.nghe}"/><g class="sheet"><rect x="96" y="196" width="336" height="388" fill="${INK.moc}"/><rect x="96" y="196" width="336" height="86" fill="${INK.gach}"/>
     <text x="264" y="256" text-anchor="middle" font-size="50" class="mark" fill="${INK.moc}">Tháng ${day.getMonth() + 1}</text><text x="264" y="494" text-anchor="middle" font-size="252" class="big" fill="${INK.cham}">${day.getDate()}</text>
     <text x="264" y="556" text-anchor="middle" font-size="40" class="mark" fill="${INK.gach}">${WEEKDAYS[day.getDay()]}</text></g>
     <g fill="${INK.cham}"><rect x="164" y="172" width="16" height="52" rx="8"/><rect x="348" y="172" width="16" height="52" rx="8"/></g></g>`) +
    `<h2 class="t h2" style="top:76px">${joined ? `Hành trình của bạn ở đây bắt đầu từ tháng ${day.getMonth() + 1}` : wholeYear(d) ? "Ngày đi làm đầu tiên của bạn trong 2026" : "Ngày đầu tiên của bạn trong sổ chấm công"}</h2>${text}`);
}

/** All the early minutes of the year, cooked as noodles: three minutes a packet. */
function noodles(d) {
  const total = d.earlyMinutes, big = total >= 60 ? [Math.round(total / 60), "giờ"] : [total, "phút"], packs = Math.floor(total / 3);
  const strand = (dd) => `<path d="${dd}" fill="none" stroke="${INK.cham}" stroke-width="17" stroke-linecap="round"/><path d="${dd}" fill="none" stroke="${INK.nghe}" stroke-width="11" stroke-linecap="round"/>`;
  const lifted = range(7).map((i) => strand(`M${238 + i * 15} 470c${i % 2 ? 14 : -14} 50 ${i % 2 ? -14 : 14} 90 0 140s${i % 2 ? -10 : 10} 50 0 70`)).join("");
  const nest = range(8).map((i) => strand(`M${96 + i * 44} 706q22 -52 44 0`)).join("") + range(6).map((i) => strand(`M${126 + i * 50} 690q20 -40 44 6`)).join("");
  return page("noodles", "ngoc", "cham", art(
    `<defs>${houndstooth("wp-hound6", INK.gach, INK.moc, 5)}<clipPath id="wp-bowl"><path d="M66 700H474C474 836 398 912 270 912S66 836 66 700Z"/></clipPath></defs>
     <g class="lift">${lifted}<path d="M206 486L620 392M206 512L640 440" stroke="${INK.cham}" stroke-width="15" stroke-linecap="round"/></g>${nest}
     <g clip-path="url(#wp-bowl)"><rect y="690" width="540" height="240" fill="${INK.gach}"/><rect y="742" width="540" height="58" fill="url(#wp-hound6)"/></g><path d="M52 700H488" stroke="${INK.cham}" stroke-width="16" stroke-linecap="round"/><path d="M206 912H334V930H206Z" fill="${INK.cham}"/>`) +
    `<h2 class="t h2" style="top:84px">Cộng hết những phút bạn đến sớm cả năm</h2>
     <div class="t row" style="top:184px"><span class="num" style="font-size:190px;color:${INK.moc}" data-fit="330" data-count="${big[0]}">${num(big[0])}</span><span class="h1">${big[1]}</span></div>
     <p class="t" style="top:362px">Đủ để nấu <b>${num(packs)} gói mì</b>, mỗi gói 3 phút.</p>`);
}

/** n small dots in a field; `at(i)` = the middle of one of them. */
function field(n, x, y, w, h) {
  const cell = Math.min(64, Math.sqrt((w * h) / Math.max(1, n))), cols = Math.max(1, Math.floor(w / cell)), step = w / cols, rowStep = Math.min(step, h / Math.ceil(n / cols));
  const at = (i) => [x + (i % cols + 0.5) * step, y + (Math.floor(i / cols) + 0.5) * rowStep];
  return { at, size: Math.min(step, rowStep), path: (from, to) => range(to - from).map((i) => { const [a, b] = at(from + i); return `M${a.toFixed(1)} ${b.toFixed(1)}h.01`; }).join("") };
}

function quiet(d) {
  const q = d.quiet, dots = field(q.people, 32, 470, 476, 400), me = Math.floor(q.people * 0.6), [x, y] = dots.at(me), r = Math.max(26, dots.size * 0.7);
  return page("quiet", "cham", "moc", art(
    `<path class="crowd" d="${dots.path(0, q.people)}" stroke="#7C78D6" stroke-width="${dots.size * 0.62}" stroke-linecap="round"/><g class="pin" style="animation-delay:.9s"><circle cx="${x}" cy="${y}" r="${r}" fill="${INK.nghe}" stroke="${INK.cham}" stroke-width="6"/>${[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => `<circle cx="${x + a * r * 0.26}" cy="${y + b * r * 0.26}" r="${r * 0.14}" fill="${INK.cham}"/>`).join("")}</g>`) +
    `<h2 class="t h2" style="top:84px">Hôm công&nbsp;ty vắng nhất mà bạn vẫn đi làm</h2>
     <div class="t num rise" style="top:196px;font-size:170px;color:${INK.nghe}" data-fit="476">${shortDate(q.date)}</div>
     <p class="t" style="top:356px">Hôm đó chỉ có <b>${num(q.people)} người</b>.<br/>Chiếc cúc vàng là bạn.</p>`);
}

function months(d) {
  const best = d.months.indexOf(Math.max(...d.months)), top = d.months[best], w = 476 / 12;
  const cones = d.months.map((hours, i) => {
    const h = Math.max(6, (hours / top) * 360), x = 32 + i * w, mine = i === best;
    return `<g class="grow" style="animation-delay:${0.2 + i * 0.06}s"><path d="M${x + 3} 850L${x + 8} ${850 - h}H${x + w - 8}L${x + w - 3} 850Z" fill="${mine ? INK.nghe : INK.moc}"/><path d="${range(Math.floor(h / 13)).map((k) => `M${x + 5} ${843 - k * 13}L${x + w - 5} ${838 - k * 13}`).join("")}" stroke="${INK.cham}" stroke-opacity=".3" stroke-width="2.5"/></g>
      <rect x="${x + 1}" y="850" width="${w - 2}" height="12" fill="${INK.cham}"/><text x="${x + w / 2}" y="892" text-anchor="middle" font-size="25" class="mark" fill="${INK.cham}">${i + 1}</text>`;
  }).join("");
  return page("months", "sen", "cham", art(cones) +
    `<h2 class="t h2" style="top:84px">Tháng chăm chỉ nhất của bạn</h2>
     <div class="t num rise" style="top:184px;font-size:150px" data-fit="476">Tháng ${best + 1}</div>
     <p class="t" style="top:330px"><b>${num(top)} giờ làm việc</b> chỉ trong một tháng.<br/>Mỗi cuộn sợi là một tháng, cao là nhiều giờ.</p>`);
}

// ---------------------------------------------------------------- new pages: team

function pulse(d) {
  const p = d.team.pulse, first = minutes(p.first.time), y = (t) => 372 + ((minutes(t) - first) / Math.max(1, p.gap)) * 440, end = p.times[p.times.length - 1].time;
  const dots = p.times.map((m, i) => {
    const side = i % 2 ? 1 : -1, x = 270 + side * (26 + (i % 5) * 26), cy = y(m.time);
    return { me: m.me, svg: `<g class="pin" style="animation-delay:${0.3 + i * 0.05}s"><path d="M270 ${cy}H${x}" stroke="${INK.cham}" stroke-width="3"/><circle cx="${x}" cy="${cy}" r="${m.me ? 36 : 16}" fill="${m.me ? INK.gach : INK.moc}" stroke="${INK.cham}" stroke-width="4"/>${m.me ? `<text x="${x}" y="${cy + 9}" text-anchor="middle" font-size="25" class="mark" fill="${INK.moc}">Bạn</text>` : ""}</g>` };
  }).sort((a, b) => a.me - b.me).map((x) => x.svg).join("");
  return page("pulse", "nghe", "cham", art(`<path d="M270 340V850" stroke="${INK.cham}" stroke-width="9" stroke-linecap="round"/>${dots}`) +
    `<h2 class="t h2" style="top:84px">Một buổi sáng của team</h2>
     <p class="t" style="top:140px"><b>${p.first.me ? "Bạn là người mở màn" : `${esc(p.first.name)} mở màn`}</b>. ${p.gap ? `${num(p.gap)} phút sau thì đông đủ cả nhà.` : "Cả team tới gần như cùng lúc!"}</p>
     <div class="t num" style="top:262px;font-size:76px">${esc(p.first.time)}</div>${p.gap ? `<div class="t num" style="top:838px;font-size:76px">${esc(end)}</div>` : ""}`);
}

function together(d) {
  const t = d.team, n = Math.min(t.size, 32), perRow = Math.min(8, Math.max(3, Math.ceil(n / Math.ceil(n / 8)))), rows = Math.ceil(n / perRow), w = 476 / perRow, k = Math.min(1.5, w / 62, 108 / 62);
  const h = Math.min(170, 400 / rows), colours = ["moc", "nghe", "troi", "ngoc"];
  const doll = (i) => {
    const row = Math.floor(i / perRow), inRow = Math.min(perRow, n - row * perRow), x = 270 + (i % perRow - (inRow - 1) / 2) * w, y = 680 + (row - (rows - 1) / 2) * h;
    return `<g transform="translate(${x} ${y})"><g class="shirt" style="animation-delay:${0.2 + i * 0.04}s"><path d="M${-w / 2} ${6 * k}Q0 ${-6 * k} ${w / 2} ${6 * k}" fill="none" stroke="${INK.cham}" stroke-width="${9 * k}"/><path d="M${-9 * k} ${-4 * k}H${9 * k}L${25 * k} ${48 * k}H${-25 * k}Z" fill="${INK[colours[i % 4]]}" stroke="${INK.cham}" stroke-width="4"/><circle cy="${-18 * k}" r="${15 * k}" fill="${INK[colours[i % 4]]}" stroke="${INK.cham}" stroke-width="4"/></g></g>`;
  };
  return page("together", "sen", "cham", art(range(n).map(doll).join("")) +
    (t.together.days
      ? `<h2 class="t h2" style="top:84px">Những ngày team đông đủ, không thiếu một ai</h2>
     <div class="t row" style="top:180px"><span class="num" style="font-size:190px;color:${INK.moc}" data-count="${t.together.days}">${num(t.together.days)}</span><span class="h1">ngày</span></div>`
      : `<h2 class="t h2" style="top:84px">Team ${num(t.size)} người, mỗi người một nhịp</h2><p class="t" style="top:200px">Chưa hôm nào đủ mặt cả nhà. Hẹn nhau một ngày trong 2027 nhé!</p>`) +
    `<p class="t" style="top:362px">Cộng lại, cả team đã làm <b>${num(t.together.hours)} giờ</b>.</p>`);
}

function pair(d) {
  const p = d.team.pair, L = 170;
  const shape = `M0 0H62V${L}Q62 ${L + 12} 78 ${L + 18}Q110 ${L + 34} 108 ${L + 58}Q104 ${L + 80} 80 ${L + 80}H38Q0 ${L + 80} 0 ${L + 40}Z`;
  const sock = (id) => `<clipPath id="${id}"><path d="${shape}"/></clipPath><path d="${shape}" fill="${INK.nghe}"/><g clip-path="url(#${id})"><rect y="44" width="120" height="210" fill="url(#wp-hound7)"/><rect width="70" height="34" fill="${INK.moc}"/></g><path d="${shape}" fill="none" stroke="${INK.cham}" stroke-width="4"/>`;
  return page("pair", "gach", "cham", art(
    `<defs>${houndstooth("wp-hound7", INK.cham, INK.nghe, 5)}</defs><path d="M-1200 268H1740" stroke="${INK.cham}" stroke-width="5"/>
     <g transform="translate(286 268) scale(1.3)"><g class="shirt" style="animation-delay:.2s">${sock("wp-sa")}</g></g><g transform="translate(254 268) scale(-1.3 1.3)"><g class="shirt" style="animation-delay:.35s">${sock("wp-sb")}</g></g>
     <g fill="${INK.moc}" stroke="${INK.cham}" stroke-width="4"><rect x="206" y="246" width="18" height="44" rx="5"/><rect x="316" y="246" width="18" height="44" rx="5"/></g>`) +
    `<h2 class="t h2" style="top:84px">Cặp bài trùng của team</h2>
     <div class="t mid num" style="top:646px;font-size:62px;color:${INK.moc}" data-fit="476">${p.me ? "Bạn" : given(p.names[0])} và ${given(p.names[1])}</div>
     <div class="t card" style="top:732px">${p.gapIn || p.gapOut ? `Thường vào lệch nhau ${num(p.gapIn)} phút, ra lệch nhau ${num(p.gapOut)} phút.` : "Thường vào và ra cùng một phút."} Như một đôi tất, thiếu một chiếc là thấy ngay!</div>`);
}

// ---------------------------------------------------------------- new pages: company

/** Every fingerprint on top of the other, next to the highest mountain of the country. */
function prints(d) {
  const n = d.company.punches, high = n * 0.02, peak = 3147, unit = 420 / Math.max(high, peak), top = 960 - high * unit, summit = 960 - peak * unit;
  const print = "M-21 0A21 25 0 0 1 21 0A21 25 0 0 1 -21 0M-13 13V-2A13 15 0 0 1 13 -2V8M-5 17V-1A5 6 0 0 1 5 -1V15";
  const stack = range(Math.ceil((960 - top) / 56) + 8).map((i) => `<g class="pin" style="animation-delay:${(0.2 + i * 0.07).toFixed(2)}s"><path transform="translate(424 ${top + 28 + i * 56})" d="${print}" fill="none" stroke="${INK.gach}" stroke-width="4" stroke-linecap="round"/></g>`).reverse().join("");
  const h = 960 - summit;
  return page("prints", "nghe", "cham", art(
    `<defs>${knit("wp-knit2", INK.ngoc, "#00A680", 1.6)}</defs><path d="M-1200 1500V${960 - h * 0.2}L-420 ${960 - h * 0.55}L-160 ${960 - h * 0.25}L60 ${960 - h * 0.6}L176 ${summit}L300 ${960 - h * 0.62}L620 ${960 - h * 0.12}L900 ${960 - h * 0.4}L1740 ${960 - h * 0.1}V1500Z" fill="url(#wp-knit2)"/>
     <path d="M176 ${summit}L${176 - 116 * 0.56} ${summit + h * 0.4 * 0.56}L150 ${summit + h * 0.16}L178 ${summit + h * 0.25}L206 ${summit + h * 0.15}L${176 + 124 * 0.56} ${summit + h * 0.38 * 0.56}Z" fill="${INK.moc}"/>
     <rect x="392" y="${top - 6}" width="64" height="${1500 - top}" fill="${INK.moc}"/>${stack}
     <text x="176" y="${summit - 46}" text-anchor="middle" font-size="26" class="mark" fill="${INK.cham}">Fansipan</text><text x="176" y="${summit - 16}" text-anchor="middle" font-size="26" class="mark" fill="${INK.cham}">${num(peak)} m</text>
     <text x="424" y="${top - 22}" text-anchor="middle" font-size="34" class="mark" fill="${INK.cham}">${num(Math.round(high))} m</text>`) +
    `<h2 class="t h2" style="top:84px">Cả năm, máy chấm công đã nhận</h2>
     <div class="t num" style="top:184px;font-size:170px" data-fit="476" data-count="${n}">${num(n)}</div>
     <p class="t" style="top:338px"><b>dấu vân tay.</b> Mỗi dấu dài 2 cm, nối lại ${high >= peak * 1.1 ? `cao gấp <b>${num(high / peak)} lần</b> đỉnh Fansipan` : `cao bằng <b>${num(Math.round((high / peak) * 100))}%</b> đỉnh Fansipan`}.</p>`);
}

/** Everybody's early minutes on one spool. */
function gathered(d) {
  const total = d.company.earlyMinutes, days = total / 1440, years = Math.floor(days / 365), rest = Math.round((days % 365) / 30.5);
  const big = years ? `${num(years)} năm${rest ? ` ${rest} tháng` : ""}` : `${num(Math.round(days))} ngày`;
  const names = ["moc", "nghe", "sen", "cham", "troi"], n = Math.min(130, d.company.people);
  const threads = names.map((name, k) => `<path class="arc" style="animation-delay:${0.2 + k * 0.15}s" pathLength="1" d="${range(n).filter((i) => (i * 3) % 5 === k).map((i) => { const u = (i + 0.5) / n - 0.5; return `M${(270 + u * 104).toFixed(1)} 606C${(270 + u * 130).toFixed(1)} 720 ${(270 + u * 900).toFixed(1)} 760 ${(270 + u * 2300).toFixed(1)} 1100`; }).join("")}" fill="none" stroke="${INK[name]}" stroke-width="2.6"/>`).join("");
  return page("gathered", "ngoc", "cham", art(
    `${threads}<g class="drop"><rect x="196" y="462" width="148" height="28" rx="7" fill="${INK.cham}"/><rect x="214" y="490" width="112" height="110" fill="${INK.gach}"/><path d="${range(9).map((i) => `M214 ${496 + i * 12}L326 ${501 + i * 12}`).join("")}" stroke="${INK.cham}" stroke-opacity=".3" stroke-width="3"/><rect x="196" y="600" width="148" height="28" rx="7" fill="${INK.cham}"/></g>`) +
    `<h2 class="t h2" style="top:84px">Gom mọi phút đến sớm của cả công&nbsp;ty, được</h2>
     <div class="t" style="top:194px"><div class="num rise" style="font-size:150px;color:${INK.moc}" data-fit="476">${big}</div><p style="margin-top:20px">Tổng cộng <b>${num(Math.round(total / 60))} giờ</b>, do ${num(d.company.people)} người góp lại, mỗi sáng một chút.</p></div>`);
}

/** The morning at the machines as a fringe: every bundle of threads is five minutes. */
function rush(d) {
  const r = d.company.rush, top = Math.max(...r.bins), w = 476 / r.bins.length, peak = r.bins.indexOf(top);
  const fringe = r.bins.map((n, i) => `<path class="thread" style="animation-delay:${0.2 + i * 0.03}s" d="${[0.2, 0.5, 0.8].map((k) => `M${(32 + (i + k) * w).toFixed(1)} 524v${(10 + (n / top) * 290).toFixed(0)}`).join("")}" stroke="${i === peak ? INK.nghe : INK.sen}" stroke-width="3"/>`).join("");
  return page("rush", "cham", "moc", art(`<path d="M-1200 524H1740" stroke="${INK.moc}" stroke-width="8"/>${fringe}${[6, 7, 8].map((h, i) => `<text x="${32 + i * 12 * w}" y="504" font-size="26" class="mark" fill="${INK.moc}">${h} giờ</text>`).join("")}`) +
    `<h2 class="t h2" style="top:84px">Phút đông nhất ở máy chấm công</h2>
     <div class="t num rise" style="top:182px;font-size:200px;color:${INK.nghe}" data-fit="476">${esc(r.time)}</div>
     <p class="t" style="top:368px">Sợi càng dài, càng nhiều người bấm.</p>
     <p class="t" style="top:852px">Kỷ lục: <b>${num(r.people)} người</b> trong cùng một phút, ngày ${shortDate(r.date)}.</p>`);
}

// ---------------------------------------------------------------- the order

const CHAPTERS = ["Bạn", "Team", "Công ty"];
const say = (chapter, draw, when) => ({ story: true, chapter, draw, when });

// The personal pages whose order differs from person to person: the rarer (top x %), the later, so everybody's story
// rises to what is most theirs. extra = only the three that say most about this person are told.
const VARIED = [
  { key: "gio-quen-thuoc", title: "Giờ quen thuộc", draw: typical, share: () => 100 },
  { key: "nghi-phep", title: "Nghỉ phép", draw: leave, share: () => 90 },
  { key: "som-nhat", title: "Sớm nhất", draw: earliest, share: (d) => d.share.earliest },
  { key: "muon-nhat", title: "Muộn nhất", draw: latest, share: (d) => d.share.latest },
  { key: "tang-ca", title: "Tăng ca", draw: overtime, share: (d) => d.share.overtime },
  { key: "chuyen-can", title: "Chuyên cần", draw: streak, when: (d) => d.streak, share: (d) => d.share.streak,
    intro: (d) => d.streak.days > 2 && tell("wave", "Đi làm sớm một hôm thì dễ. Đều đặn nhiều ngày liền mới khó.", "Còn kỷ lục của bạn là...", "Bấm để xem") },
  { key: "cot-moc", title: "Cột mốc", draw: milestones, when: (d) => d.milestones?.length, share: (d) => (d.milestones[d.milestones.length - 1].place / d.company.people) * 100 },
  { key: "ngay-dai-nhat", title: "Ngày lâu nhất", draw: longestDay, when: (d) => d.longest, share: (d) => d.share.longest },
  { key: "sat-gio", title: "Sát giờ nhất", extra: true, draw: closeCall, when: (d) => d.closeCall, share: (d) => (d.closeCall.seconds < 60 ? 15 : 60),
    intro: () => tell("spiral", "Có một buổi sáng, bạn suýt nữa thì không kịp.", "Suýt tới mức nào?", "Bấm để xem") },
  { key: "phut-may-man", title: "Phút may mắn", extra: true, draw: lucky, when: (d) => d.lucky, share: () => 50 },
  { key: "ngay-trong-tuan", title: "Ngày trong tuần", extra: true, draw: weekdays, when: (d) => new Set(d.weekdays).size > 1, share: () => 55 },
  { key: "phut-den-som", title: "Phút đến sớm", extra: true, draw: noodles, when: (d) => d.earlyMinutes >= 30, share: (d) => d.share.minutes,
    intro: () => tell("loops", "Mỗi sáng bạn đến sớm một chút.", "Cộng hết cả năm lại, bạn đoán được bao lâu không?", "Bấm để xem") },
  { key: "ngay-vang", title: "Ngày vắng nhất", extra: true, draw: quiet, when: (d) => d.quiet, share: (d) => (d.quiet.people / d.company.people) * 100 },
  { key: "thang-cham-nhat", title: "Tháng chăm nhất", extra: true, draw: months, when: (d) => d.months, share: () => 45 },
];
function personal(d) {
  const told = VARIED.filter((p) => !p.when || p.when(d)).map((p) => ({ ...p, chapter: 0, rare: p.share(d) })).sort((a, b) => b.rare - a.rare);
  const extras = told.filter((p) => p.extra).slice(-3);
  return told.filter((p) => !p.extra || extras.includes(p)).flatMap((p) => (p.intro?.(d) ? [say(0, p.intro), p] : [p]));
}

// story = narration, never saved; when = left out for people without that data
const OPENING = [
  say(0, (d) => tell("loops", `Chào ${given(d.name).replace(/ /g, "&nbsp;")}!`, "Thêm một năm đi làm vừa khép lại.")),
  say(0, (d) => tell("wave", `Tụi mình đã gom lại ${num(d.workedDays)}&nbsp;ngày bạn đồng hành cùng Thành&nbsp;Công`, "từng lần chấm công, từng buổi về muộn.")),
  say(0, () => tell("heart", "Cứ đều đặn mỗi ngày, bạn đã để lại nhiều thành tích bất ngờ lắm đó.", "Cùng khám phá Wrapped đi làm 2026 của bạn nào!", "Bấm để bắt đầu")),
  { key: "mo-dau", title: "Mở đầu", chapter: 0, draw: cover },

  say(0, () => tell("one", "Chuyện của riêng bạn", "Mọi hành trình đều có ngày đầu tiên.")),
  { key: "ngay-dau-tien", title: "Ngày đầu tiên", chapter: 0, draw: start, when: (d) => d.start },
];
const REST = [
  say(0, askRank),
  { key: "thu-hang", title: "Thứ hạng", chapter: 0, draw: percentile },
  { key: "ban-cham-cong", title: "Bạn chấm công", chapter: 0, draw: buddy },
  { key: "tam-vai", title: "Tấm vải của bạn", chapter: 0, draw: yearCloth },
  { key: "huy-hieu", title: "Huy hiệu", chapter: 0, draw: badges, when: (d) => d.badges?.length > 2 },
  say(0, () => tell("spiral", "Gom hết những thói quen đó lại, tụi mình thấy bạn rất giống một nhân vật.", "Đoán xem là ai?", "Bấm để lật lá bài"), (d) => d.persona),
  { key: "nhan-vat", title: "Nhân vật", chapter: 0, draw: persona, when: (d) => d.persona },

  say(1, (d) => tell("two", "Chuyện của team bạn", `Không ai dệt nên tấm vải một mình. Bên cạnh bạn còn có ${num(d.team.size - 1)}&nbsp;đồng đội.`), (d) => d.team),
  { key: "hang-cua-team", title: "Hạng của team", chapter: 1, draw: teamRank, when: (d) => d.team?.teams > 1 },
  { key: "buoi-sang", title: "Buổi sáng của team", chapter: 1, draw: pulse, when: (d) => d.team?.pulse },
  { key: "dong-du", title: "Đông đủ", chapter: 1, draw: together, when: (d) => d.team?.together },
  say(1, askTeam, (d) => d.team && d.quiz),
  { key: "guong-mat", title: "Gương mặt", chapter: 1, draw: awards, when: (d) => d.team },
  { key: "cap-bai-trung", title: "Cặp bài trùng", chapter: 1, draw: pair, when: (d) => d.team?.pair },
  say(1, () => tell("wave", "Còn bạn thì sao?", "Trong team, bạn đứng thứ mấy?", "Bấm để xem thứ hạng"), (d) => d.team),
  { key: "ban-trong-team", title: "Bạn trong team", chapter: 1, draw: meInTeam, when: (d) => d.team },

  say(2, (d) => tell("three", "Chuyện của cả nhà Thành&nbsp;Công", `${num(d.company.people)} con người, cùng dệt nên một năm.`)),
  { key: "gio-lam-cong-ty", title: "Giờ làm công ty", chapter: 2, draw: companyHours },
  say(2, askPrints, (d) => d.company.punches),
  { key: "dau-van-tay", title: "Dấu vân tay", chapter: 2, draw: prints, when: (d) => d.company.punches },
  say(2, () => tell("coil", "Mỗi sáng có một phút, cả công&nbsp;ty cùng dồn về máy chấm công.", "Đoán xem là mấy giờ?", "Bấm để xem"), (d) => d.company.rush),
  { key: "phut-dong-nhat", title: "Phút đông nhất", chapter: 2, draw: rush, when: (d) => d.company.rush },
  { key: "gom-phut-som", title: "Gom phút đến sớm", chapter: 2, draw: gathered, when: (d) => d.company.earlyMinutes },
  { key: "nghi-le", title: "Nghỉ lễ", chapter: 2, draw: holidays, when: (d) => d.holidays },

  say(2, () => tell("circle", "Vậy là sợi chỉ của năm 2026 đã đi hết một vòng.", "Mỗi ngày của bạn là một mũi chỉ trong tấm vải chung này.")),
  say(2, (d) => tell("heart", "Trong tấm vải đó, có một điều ở bạn mà tụi mình trân trọng nhất.", "Đoán xem là gì?", "Bấm để xem")),
  { key: "dieu-tran-trong", title: "Điều trân trọng nhất", chapter: 2, draw: mine },
  say(2, (d) => tell("wave", `${given(d.name).replace(/ /g, "&nbsp;")} ơi, tụi mình có viết cho bạn một lá thư.`, "Chỉ gửi riêng bạn thôi.", "Bấm để mở thư")),
  { key: "la-thu", title: "Lá thư", chapter: 2, draw: letter },
  { key: "loi-chuc", title: "Lời chúc", chapter: 2, draw: wish },
  { key: "tong-ket", title: "Tổng kết", chapter: 2, draw: summary },
];
const wrappedSteps = (d) => [...OPENING, ...personal(d), ...REST].filter((p) => !p.when || p.when(d));
