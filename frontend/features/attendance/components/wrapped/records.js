// Pages made to be compared with a colleague: milestones, the longest day and badges.

const thanOthers = (share) => `hơn <b>${num(Math.max(1, Math.min(99, Math.floor(100 - share))))}%</b> mọi người`;

// a comparison is only said when it is a compliment

/** Hours of work reached during the year: every milestone is a higher pile of folded cloth. */
function milestones(d) {
  const all = d.milestones.slice(-5), last = all[all.length - 1], w = Math.min(150, 476 / all.length), x0 = 270 - (all.length * w) / 2, proud = (m) => m.place <= d.company.people / 2, colours = ["moc", "troi", "sen", "ngoc", "nghe"];
  const piles = all.map((m, i) => {
    const x = x0 + i * w, folds = 13 - (all.length - 1 - i) * 2, y = 960 - folds * 30, middle = x + w / 2, colour = i === all.length - 1 ? "nghe" : colours[i];
    return `<g class="grow" style="animation-delay:${0.2 + i * 0.15}s">${range(folds + 20).map((k) => `<rect x="${x + 3}" y="${y + k * 30}" width="${w - 6}" height="28" rx="12" fill="${INK[colour]}" stroke="${INK.cham}" stroke-width="3"/>`).join("")}</g>
      <g class="pin" style="animation-delay:${0.6 + i * 0.15}s" text-anchor="middle" fill="${INK.cham}"><text x="${middle}" y="${y - (proud(m) ? 68 : 42)}" font-size="38" class="mark" fill="${INK.moc}">${num(m.hours)}</text><text x="${middle}" y="${y - (proud(m) ? 40 : 14)}" font-size="21" font-weight="700">${shortDate(m.date)}</text>${proud(m) ? `<text x="${middle}" y="${y - 14}" font-size="21" font-weight="700">thứ ${num(m.place)}</text>` : ""}</g>`;
  }).join("");
  return page("milestones", "gach", "cham", art(piles) +
    `<h2 class="t h2" style="top:84px">Cột mốc giờ làm của&nbsp;bạn</h2>
     <div class="t" style="top:138px"><div class="num rise" style="font-size:150px;color:${INK.moc}" data-fit="476">${num(last.hours)} giờ</div>
     <p style="margin-top:14px">Bạn chạm mốc này ngày <b>${shortDate(last.date)}</b>${proud(last) ? `, <b>đứng thứ ${num(last.place)}</b> trong công&nbsp;ty.` : ". Mốc tiếp theo đang chờ bạn!"}</p></div>`);
}

/** The longest day as a knitted scarf: a stripe is an hour, from morning yellow to night blue. */
function longestDay(d) {
  const l = d.longest, from = minutes(l.in), stay = l.minutes, h = Math.floor(stay / 60), top = 446, long = 420, unit = long / (stay / 60);
  const hour = (i) => (from + i * 60) % 1440; // a night shift ends on the next day
  const tone = (clock) => INK[clock < 5 * 60 ? "cham" : clock < 9 * 60 ? "nghe" : clock < 12 * 60 ? "moc" : clock < 15 * 60 ? "gach" : clock < 18 * 60 ? "sen" : "cham"];
  const stripes = range(Math.ceil(stay / 60)).map((i) => `<rect x="60" y="${top + i * unit}" width="210" height="${Math.min(unit, long - i * unit) + 0.5}" fill="${tone(hour(i))}"/>`).join("");
  const labels = range(h + 1).filter((i) => i % 3 === 0 && i * unit < long - 40).map((i) => `<path d="M278 ${top + i * unit}h26" stroke="${INK.cham}" stroke-width="4"/><text x="316" y="${top + i * unit + 10}" font-size="30" class="mark" fill="${INK.cham}">${String(Math.floor(hour(i) / 60)).padStart(2, "0")}:${String(hour(i) % 60).padStart(2, "0")}</text>`).join("");
  return page("longest", "troi", "cham", art(
    `<defs><pattern id="wp-knit3" width="20" height="16" patternUnits="userSpaceOnUse"><path d="M0 3L10 13L20 3" fill="none" stroke="${INK.cham}" stroke-width="3" opacity=".22"/></pattern></defs>
     <g class="unroll"><path d="${range(15).map((i) => `M${67 + i * 14} ${top - 26}v26M${67 + i * 14} ${top + long}v26`).join("")}" stroke="${INK.cham}" stroke-width="5" stroke-linecap="round"/>${stripes}<rect x="60" y="${top}" width="210" height="${long}" fill="url(#wp-knit3)"/><rect x="60" y="${top}" width="210" height="${long}" fill="none" stroke="${INK.cham}" stroke-width="4"/></g>
     ${labels}<path d="M278 ${top + long}h26" stroke="${INK.gach}" stroke-width="6"/><text x="316" y="${top + long + 14}" font-size="44" class="mark" fill="${INK.gach}">${esc(l.out)}</text>`) +
    `<h2 class="t h2" style="top:84px">Ngày bạn ở công&nbsp;ty lâu nhất</h2>
     <div class="t" style="top:184px"><div class="num rise" style="font-size:120px" data-fit="476">${h} giờ ${stay % 60 ? `${stay % 60} phút` : ""}</div>
     <p style="margin-top:14px"><b>${longDate(l.date)}.</b> ${d.share.longest <= 50 ? `Lâu ${thanOthers(d.share.longest)}. ` : ""}Tối đó chắc bạn ngủ ngon lắm!</p></div>`);
}

const BADGES = {
  full100: ["100", "ngày đủ công"], full200: ["200", "ngày đủ công"], streak10: ["10", "ngày liên tiếp"], streak30: ["30", "ngày liên tiếp"],
  before7: ["7:00", "có hôm đến trước"], after20: ["20:00", "có hôm về sau"], wire: ["60s", "phút cuối vẫn kịp"], overtime50: ["50h", "tăng ca cả năm"],
  month200: ["200h", "trong một tháng"], early20: ["20h", "đến sớm cả năm"], rest5: ["5", "ngày phép liền"], quiet: ["1", "hôm vắng vẫn đi"],
};

/** Sewn patches. What is not earned stays as the chalk line where it would go. */
function badges(d) {
  const colours = ["gach", "nghe", "sen", "ngoc", "moc"], keys = Object.keys(BADGES);
  const shapes = ["M0 -48A48 48 0 1 1 -.1 -48Z", "M-42 -44H42V8Q38 40 0 52Q-38 40 -42 8Z", "M0 -52L45 -26V26L0 52L-45 26V-26Z"];
  const patches = keys.map((key, i) => {
    const x = 32 + (i % 4 + 0.5) * 119, y = 462 + Math.floor(i / 4) * 164, own = d.badges.includes(key), shape = shapes[(i + Math.floor(i / 4)) % 3], [big, small] = BADGES[key];
    const words = small.split(" "), half = Math.ceil(words.length / 2), lines = [words.slice(0, half).join(" "), words.slice(half).join(" ")];
    return `<g transform="translate(${x} ${y})"><g ${own ? `class="pin" style="animation-delay:${0.3 + i * 0.07}s"` : 'opacity=".45"'}><path d="${shape}" fill="${own ? INK[colours[(i * 2 + Math.floor(i / 4)) % 5]] : "none"}" stroke="${INK.cham}" stroke-width="${own ? 4 : 3}" ${own ? "" : 'stroke-dasharray="7 7"'}/>${own ? `<path transform="scale(.84)" d="${shape}" fill="none" stroke="${INK.cham}" stroke-width="2.5" stroke-dasharray="8 6"/>` : ""}
      <text y="11" text-anchor="middle" font-size="${big.length > 4 ? 25 : big.length > 3 ? 29 : 35}" class="big" fill="${INK.cham}">${big}</text><text y="76" text-anchor="middle" font-size="18" font-weight="700" fill="${INK.cham}">${lines[0]}</text><text y="97" text-anchor="middle" font-size="18" font-weight="700" fill="${INK.cham}">${lines[1]}</text></g></g>`;
  }).join("");
  return page("badges", "nhat", "cham", art(patches) +
    `<h2 class="t h2" style="top:84px">Bộ huy hiệu của bạn</h2>
     <div class="t row" style="top:138px"><span class="num" style="font-size:190px;color:${INK.gach}" data-count="${d.badges.length}">${d.badges.length}</span><span class="h1">trên ${keys.length}</span></div>
     <p class="t" style="top:326px">${d.share.badges <= 50 ? `Nhiều ${thanOthers(d.share.badges)} ở công&nbsp;ty.` : "Những ô còn trống đang chờ bạn trong 2027."}</p>`);
}
