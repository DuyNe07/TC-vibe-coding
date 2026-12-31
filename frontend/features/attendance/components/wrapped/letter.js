// What is most personal about somebody: the thing they do that few others in the company do. It decides the page made
// for them, their letter of wishes, and (story.js) the order in which their year is told.
//
// share(d) = top x % of the company, the lower the rarer. Nobody is left out: "present" fits everybody and never compares.
// kin = facts that tell the same story; a letter uses at most one of each.

const top50 = (share) => (share <= 50 ? share : null);
const moreThan = (share, what) => `${what} hơn ${num(Math.min(99, Math.floor(100 - share)))}${PERCENT} mọi người ở công&nbsp;ty.`;
const fullDays = (d) => [...d.days].filter((k) => k === "f").length;
const SPECIAL = {
  joined: { kin: "new", bg: "troi", share: (d) => (d.start?.type === "joined" ? (d.workedDays < 60 ? 0 : 12) : null),
    hero: (d) => [shortDate(d.start.date), "ngày bạn về đây"], proof: () => "Từ hôm đó, nhà mình đông thêm một người.",
    wish: "Chúc bạn sớm thấy nơi này thân như nhà. Năm mới có thêm nhiều bạn mới, nhiều bữa trưa rôm rả và thật nhiều chuyện vui để kể." },
  early: { kin: "morning", bg: "nghe", share: (d) => top50(d.rank.early),
    hero: (d) => [d.typical.in, "giờ bạn thường đến"], proof: (d) => moreThan(d.rank.early, "Bạn đến sớm"),
    wish: "Chúc mỗi sáng của bạn đều thong thả: đường thoáng, trời đẹp, ly cà phê còn nóng và một ngày dễ chịu đang chờ." },
  earliest: { kin: "morning", bg: "nghe", share: (d) => top50(d.share.earliest),
    hero: (d) => [d.earliest.time, `sáng ${shortDate(d.earliest.date)}`], proof: (d) => (d.earliest.before ? `Hôm đó ${d.earliest.before <= 20 ? "chỉ" : "có"} ${num(d.earliest.before)} người đến trước bạn.` : "Hôm đó chưa ai đến trước bạn."),
    wish: "Chúc bạn những giấc ngủ thật sâu. Sáng nào thức dậy cũng thấy nhẹ người, và có một điều vui để mong tới." },
  minutes: { kin: "morning", bg: "nghe", share: (d) => (d.earlyMinutes >= 120 ? top50(d.share.minutes) : null),
    hero: (d) => [`${num(Math.round(d.earlyMinutes / 60))} giờ`, "bạn đến sớm cả năm"], proof: (d) => moreThan(d.share.minutes, "Cộng lại nhiều"),
    wish: "Chúc bạn luôn có dư một chút thời gian cho riêng mình: ăn sáng thật ngon, nghe hết một bài hát, gọi về nhà một cuộc." },
  late: { kin: "evening", bg: "cham", share: (d) => top50(d.rank.late),
    hero: (d) => [d.typical.out, "giờ bạn thường về"], proof: (d) => moreThan(d.rank.late, "Bạn ở lại trễ"),
    wish: "Chúc bạn có thật nhiều buổi chiều về sớm, kịp bữa cơm nhà còn nóng và kịp ngắm hoàng hôn trên đường về." },
  latest: { kin: "evening", bg: "cham", share: (d) => top50(d.share.latest),
    hero: (d) => [d.latest.time, `tối ${shortDate(d.latest.date)}`], proof: (d) => (d.latest.after ? `Hôm đó ${d.latest.after <= 20 ? "chỉ" : "có"} ${num(d.latest.after)} người về sau bạn.` : "Bạn là người về cuối cùng hôm đó."),
    wish: "Chúc công việc của bạn luôn xong sớm. Đường về nhà lúc nào cũng còn sáng, và luôn có người đợi cửa." },
  overtime: { kin: "evening", bg: "sen", share: (d) => (d.overtime.hours >= 8 ? top50(d.share.overtime) : null),
    hero: (d) => [`${num(d.overtime.hours)} giờ`, "bạn ở lại tăng ca"], proof: (d) => moreThan(d.share.overtime, "Bạn góp thêm giờ nhiều"),
    wish: "Chúc bạn việc gọn hơn, nhẹ hơn, để có thêm thật nhiều giờ cho gia đình và những người mình thương." },
  full: { kin: "steady", bg: "ngoc", share: (d) => top50(d.rank.full),
    hero: (d) => [`${num(fullDays(d))} ngày`, "đủ công trong năm"], proof: (d) => moreThan(d.rank.full, "Bạn chuyên cần"),
    wish: "Chúc sự bền bỉ của bạn được đáp lại xứng đáng: việc thuận tay, lòng thuận ý, và tin vui đến đều như cách bạn đi làm." },
  streak: { kin: "steady", bg: "ngoc", share: (d) => (d.streak?.days >= 5 ? top50(d.share.streak) : null),
    hero: (d) => [`${num(d.streak.days)} ngày`, "liền nhau đủ 8 tiếng"], proof: (d) => moreThan(d.share.streak, "Chuỗi của bạn dài"),
    wish: "Chúc bạn một chuỗi ngày vui thật dài. Hôm nào lỡ mệt thì cứ nghỉ, vì niềm vui sẽ nối lại ngay hôm sau." },
  quiet: { kin: "quiet", bg: "troi", share: (d) => (d.quiet ? top50((d.quiet.people / d.company.people) * 100) : null),
    hero: (d) => [shortDate(d.quiet.date), "bạn vẫn đi làm"], proof: (d) => `Hôm đó cả công&nbsp;ty chỉ có ${num(d.quiet.people)} người.`,
    wish: "Chúc bạn những kỳ nghỉ thật trọn vẹn: tắt chuông điện thoại, ở bên người mình thương, không phải nghĩ tới việc." },
  present: { kin: "present", bg: "sen", share: () => 100,
    hero: (d) => [`${num(d.workedDays)} ngày`, "bạn có mặt ở đây"], proof: () => "Có hôm vui, có hôm mệt, bạn vẫn đến.",
    wish: "Chúc bạn một năm nhẹ nhàng, sức khoẻ thật tốt, và ngày nào cũng có ít nhất một lần cười thật to." },
};

/** The rarest first, one of each kin. */
function specials(d) {
  const kins = new Set();
  return Object.values(SPECIAL).map((s) => ({ ...s, rare: s.share(d) })).filter((s) => s.rare !== null).sort((a, b) => a.rare - b.rare)
    .filter((s) => !kins.has(s.kin) && kins.add(s.kin));
}

/** A round of embroidery. The ring of stitches is their own year, one stitch a day: nobody else has the same. */
function mine(d) {
  const s = specials(d)[0], [big, small] = s.hero(d), dark = s.bg === "cham", all = d.days.length;
  const stitches = Object.entries(DAY_KINDS).map(([kind, [, colour]]) => {
    const path = [...d.days].map((k, i) => {
      if (k !== kind) return "";
      const a = (i / all) * Math.PI * 2 - Math.PI / 2, [x, y] = [Math.cos(a), Math.sin(a)];
      return `M${(x * 168).toFixed(1)} ${(y * 168).toFixed(1)}L${(x * 198).toFixed(1)} ${(y * 198).toFixed(1)}`;
    }).join("");
    return path && `<path d="${path}" stroke="${INK[colour]}" stroke-width="2.7"/>`;
  }).join("");
  return page("mine", s.bg, dark ? "moc" : "cham", art(
    `<g transform="translate(270 442)"><g class="pop"><circle r="222" fill="${INK.gach}" stroke="${INK.cham}" stroke-width="4"/><circle r="206" fill="${INK.moc}" stroke="${INK.cham}" stroke-width="4"/></g>
     <mask id="wp-ring"><circle class="arc" r="184" fill="none" stroke="#fff" stroke-width="40" pathLength="1" stroke-dasharray="1" transform="rotate(-90)"/></mask><g mask="url(#wp-ring)">${stitches}</g></g>`) +
    `<h2 class="t h2" style="top:84px">Điều tụi mình trân trọng nhất ở bạn</h2>
     <div class="t mid num" style="top:384px;font-size:104px;color:${INK.gach}" data-fit="286">${esc(big)}</div>
     <p class="t mid" style="top:488px;font-size:23px;color:${INK.cham}"><b>${small}</b></p>
     <p class="t h2" style="top:700px">${s.proof(d)}</p>
     <p class="t" style="top:884px;font-size:21px">Mỗi mũi chỉ trên vòng tròn là một ngày trong 2026 của bạn.</p>`);
}

/** The letter: only wishes, no figures. The first two are chosen by what is special about this person. */
function letter(d) {
  const [first, second] = specials(d);
  const lines = [
    first.kin === "new" ? "Cảm ơn bạn đã chọn về với Thành&nbsp;Công trong năm 2026." : "Cảm ơn bạn đã đi cùng Thành&nbsp;Công suốt năm 2026.",
    first.wish,
    ...(second ? [second.wish] : []),
    "Chúc gia đình bạn luôn mạnh khoẻ, đủ đầy, trong nhà lúc nào cũng có tiếng cười.",
    "Năm mới hạnh phúc, và mình lại cùng nhau đi tiếp nhé!",
  ];
  const w = 492 / d.days.length, band = [...d.days].map((k, i) => (DAY_KINDS[k] ? `<rect x="${(24 + i * w).toFixed(2)}" y="84" width="${(w + 0.3).toFixed(2)}" height="26" fill="${INK[DAY_KINDS[k][1]]}"/>` : "")).join("");
  const key = d.persona?.key, holes = range(9).map((i) => `M${376 + i * 14} 132h.01M${376 + i * 14} 272h.01`).join("") + range(9).map((i) => `M370 ${140 + i * 15.5}h.01M494 ${140 + i * 15.5}h.01`).join("");
  return page("letter", first.bg === "sen" ? "nghe" : "sen", "cham", art(
    `<rect x="24" y="84" width="492" height="846" fill="${INK.moc}"/>${band}` +
    (key ? `<g class="pin" style="animation-delay:.3s"><rect x="370" y="132" width="124" height="140" fill="${INK[PERSONAS[key].bg]}"/><path d="${holes}" stroke="${INK.moc}" stroke-width="9" stroke-linecap="round"/><svg x="382" y="142" width="100" height="120" viewBox="-170 -200 340 360">${PERSONAS[key].face}</svg></g>` : "")) +
    `<div class="t mail" style="top:150px"><h2 class="h1" data-fit="${key ? 300 : 420}">Gửi ${given(d.name)},</h2>${lines.map((text, i) => `<p style="animation-delay:${0.4 + i * 0.5}s">${text}</p>`).join("")}<p style="animation-delay:${0.4 + lines.length * 0.5}s">Thương mến,<br/><b>Tụi mình ở Thành&nbsp;Công</b></p></div>`);
}
