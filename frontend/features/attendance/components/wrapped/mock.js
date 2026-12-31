// Invented people and numbers, only for preview.html. The shape is what the backend will have to return.
/** One letter per day of 2026: f full, s short, m missing fingerprint, l leave, h holiday, o day off, x not here yet. */
function mockDays({ from = "2026-01-01", leave = [], short = 13, missing = 61 } = {}) {
  const holidays = ["01-01", "02-16", "02-17", "02-18", "02-19", "02-20", "04-27", "04-30", "05-01", "09-01", "09-02"];
  return Array.from({ length: 365 }, (_, i) => {
    const day = new Date(Date.UTC(2026, 0, 1 + i)), iso = day.toISOString().slice(0, 10), weekday = day.getUTCDay();
    if (iso < from) return "x";
    if (holidays.includes(iso.slice(5))) return "h";
    if (weekday % 6 === 0) return "o";
    if (leave.some(([a, b]) => iso >= a && iso <= b)) return "l";
    if (iso >= "2026-03-02" && iso <= "2026-04-21") return "f";
    return i % missing === 7 ? "m" : (i * 7) % short === 3 ? "s" : "f";
  }).join("");
}
const base = {
  year: 2026,
  name: "Nguyễn Minh Anh",
  workedDays: 241,
  days: mockDays({ leave: [["2026-07-13", "2026-07-20"], ["2026-05-22", "2026-05-22"], ["2026-11-09", "2026-11-10"]] }),
  closeCall: { seconds: 12, time: "07:59:48", shift: "08:00", date: "2026-10-08" }, // null when never close
  lucky: { time: "07:23", times: 19 }, // the minute of arrival that came back most often
  weekdays: ["07:41", "07:26", "07:12", "07:22", "07:33"], // median arrival, Monday to Friday
  persona: { key: "ga", days: 214 }, // ga | cu | dongho | tho | ong | meo
  quiz: ["Phạm Đức Long", "Đỗ Khánh Linh"], // two people of the team who are NOT its most diligent one (team.best.full); null in a team of fewer than 3
  earliest: { time: "05:52", date: "2026-04-14", before: 2 }, // before = people of the company who punched in earlier that day
  latest: { time: "21:47", date: "2026-09-28", after: 1 }, // after = people who left later that day
  streak: { days: 37, from: "2026-03-02", to: "2026-04-21" }, // full 8 hours, Saturdays / Sundays / holidays skipped
  leave: { days: 6, from: "2026-07-13", to: "2026-07-20" }, // null when no leave was taken
  typical: { in: "07:24", out: "17:08" }, // median
  rank: { early: 8, late: 31, full: 22 }, // top x % of the company: 100 - x % of the people do it less
  milestones: [["2026-01-22", 41, 100], ["2026-04-01", 58, 500], ["2026-06-30", 49, 1000], ["2026-09-24", 40, 1500], ["2026-12-09", 37, 2000]].map(([date, place, hours]) => ({ date, place, hours })), // place = the how-manieth of the company to get there
  longest: { date: "2026-09-28", in: "07:19", out: "21:47", minutes: 868 },
  badges: ["full100", "full200", "streak10", "streak30", "before7", "after20", "wire", "overtime50", "rest5", "quiet"],
  share: { earliest: 6, latest: 11, streak: 4, overtime: 12, minutes: 9, longest: 14, badges: 12 }, // the same top x %, for the other facts
  start: { type: "first", date: "2026-01-02", time: "07:12", place: 12, of: 463 }, // "joined": came during the year
  months: [178, 121, 196, 183, 171, 188, 164, 190, 172, 208, 181, 194], // hours of work; null when fewer than 3 months
  earlyMinutes: 3912, // before the shift, the whole year
  quiet: { date: "2026-02-13", people: 61 }, // null when they never came on a nearly empty day
  overtime: { hours: 64 },
  buddy: { name: "Trần Quốc Bảo", team: "Nhóm Kho vải", gapIn: 1, gapOut: 2 }, // minutes; null when nobody matches
  team: {
    name: "Tổ Kế hoạch", teams: 42, size: 11,
    rank: { early: 3, full: 5, late: 17 }, // place of the team among all teams
    best: {
      full: { name: "Lê Thu Hà", value: "243 ngày" },
      early: { name: "Phạm Đức Long", value: "06:58" },
      late: { name: "Trần Quốc Bảo", value: "18:21" },
      hard: { name: "Đỗ Khánh Linh", value: "2.214 giờ" },
    },
    me: { early: 2, full: 3, hours: 4 }, // my place in the team
    pulse: { first: { name: "Phạm Đức Long", time: "06:58", me: false }, gap: 49, times: ["06:58", "07:24", "07:26", "07:31", "07:33", "07:38", "07:40", "07:44", "07:45", "07:46", "07:47"].map((time, i) => ({ time, me: i === 1 })) },
    together: { days: 132, hours: 23410 }, // days everybody of the team was there
    pair: { names: ["Lê Thu Hà", "Phạm Đức Long"], me: false, gapIn: 0, gapOut: 1 },
  },
  company: {
    hours: 1093412, people: 516, since: "2026-01-02", punches: 236480, earlyMinutes: 1418880,
    rush: { time: "07:54", people: 41, date: "2026-11-16", bins: [14, 7, 7, 6, 3, 3, 8, 4, 12, 20, 31, 48, 88, 77, 115, 341, 488, 378, 495, 706, 905, 2693, 2627, 2845, 985, 122, 38, 27, 16, 13, 18, 11, 11, 14, 10, 8] },
  },
  holidays: { days: 11, list: [{ name: "Tết Dương lịch", days: 1 }, { name: "Tết Nguyên đán", days: 5 }, { name: "Giỗ Tổ Hùng Vương", days: 1 }, { name: "30/4 và 1/5", days: 2 }, { name: "Quốc khánh", days: 2 }] },
};

const WRAPPED_MOCKS = {
  "Có tăng ca": base,
  "Không tăng ca": { ...base, name: "Lê Thu Hà", overtime: { hours: 0 }, persona: { key: "meo", days: 228 }, closeCall: { seconds: 185, time: "07:56:55", shift: "08:00", date: "2026-03-19" }, earliest: { ...base.earliest, before: 0 }, latest: { time: "17:32", date: "2026-06-05", after: 412 }, rank: { early: 46, late: 93, full: 3 }, share: { earliest: 52, latest: 97, streak: 20, overtime: 100, minutes: 40, longest: 83, badges: 47 }, longest: { date: "2026-03-03", in: "07:31", out: "17:32", minutes: 601 }, badges: ["full100", "full200", "streak10", "early20", "rest5", "quiet"],
    team: { ...base.team, best: { ...base.team.best, full: { ...base.team.best.full, me: true } }, me: { early: 7, full: 1, hours: 6 } } },
  "Tên dài, số lớn, không nghỉ phép": { ...base, name: "Nguyễn Hoàng Phương Nghiêng", workedDays: 250, days: mockDays({ short: 40, missing: 400 }), persona: { key: "ong", days: 198 }, lucky: { time: "06:05", times: 104 }, quiz: ["Nguyễn Trần Bảo Châu Uyên Phương", "Lê Vũ"], streak: { days: 142, from: "2026-01-05", to: "2026-08-04" }, leave: null, overtime: { hours: 287.5 }, rank: { early: 0.5, late: 100, full: 1 }, share: { earliest: 2, latest: 90, streak: 1, overtime: 2, minutes: 1, longest: 3, badges: 1 }, badges: ["full100", "full200", "streak10", "streak30", "before7", "after20", "wire", "overtime50", "month200", "early20", "quiet"],
    buddy: { name: "Trương Nguyễn Hoàng Khương Duy", gapIn: 0, gapOut: 0 }, company: { ...base.company, hours: 12904155 },
    team: { ...base.team, name: "Tổ Kiểm tra chất lượng thành phẩm", teams: 118, size: 38, rank: { early: 1, full: 118, late: 64 }, me: { early: 38, full: 1, hours: 20 },
      best: { ...base.team.best, hard: { name: "Trương Nguyễn Hoàng Khương Duy", value: "2.914 giờ" } } } },
  "Mới vào làm": { ...base, name: "Hồ An", workedDays: 13, days: mockDays({ from: "2026-12-14", leave: [["2026-12-24", "2026-12-24"]] }), closeCall: null, earliest: { time: "07:41", date: "2026-12-22", before: 74 }, latest: { time: "18:32", date: "2026-12-29", after: 21 }, typical: { in: "07:50", out: "17:06" }, lucky: { time: "07:58", times: 2 }, weekdays: ["07:50", "07:50", "07:50", "07:50", "07:50"], persona: { key: "tho", days: 9 }, streak: { days: 1, from: "2026-12-14", to: "2026-12-14" }, share: { earliest: 71, latest: 64, streak: 99, overtime: 58, minutes: 88, longest: 69, badges: 96 }, milestones: [{ hours: 100, date: "2026-12-30", place: 502 }], longest: { date: "2026-12-29", in: "07:48", out: "18:32", minutes: 644 }, badges: [], start: { type: "joined", date: "2026-12-14", time: "07:51", place: 201, of: 455 }, months: null, earlyMinutes: 61, quiet: null, leave: { days: 1, from: "2026-12-24", to: "2026-12-24" }, overtime: { hours: 1.5 }, buddy: null,
    team: { ...base.team, teams: 6, size: 3, rank: { early: 1, full: 6, late: 2 }, me: { early: 1, full: 3, hours: 3 } } },
  "Vào giữa năm": { ...base, name: "Phan Gia Huy", workedDays: 148, days: mockDays({ from: "2026-05-18" }), start: { type: "joined", date: "2026-05-18", time: "07:32", place: 88, of: 471 }, rank: { early: 6, late: 72, full: 40 }, months: [0, 0, 0, 0, 82, 178, 184, 171, 190, 201, 176, 188], quiet: { date: "2026-08-31", people: 74 }, earliest: { time: "06:21", date: "2026-08-11", before: 4 }, streak: { days: 24, from: "2026-06-08", to: "2026-07-09" }, share: { earliest: 5, latest: 70, streak: 24, overtime: 12, minutes: 8, longest: 22, badges: 40 }, milestones: [{ hours: 100, date: "2026-06-04", place: 497 }, { hours: 500, date: "2026-08-19", place: 488 }, { hours: 1000, date: "2026-11-10", place: 471 }], badges: ["full100", "streak10", "before7", "after20", "wire", "overtime50", "month200"], persona: { key: "sutu", days: 57 } },
  // one per character, each with something else that stands out
  ...Object.fromEntries(Object.keys(PERSONAS).filter((key) => key !== "ga").map((key) => {
    const plain = { ...base, rank: { early: 61, late: 58, full: 57 }, share: { earliest: 66, latest: 63, streak: 60, overtime: 59, minutes: 70, longest: 52, badges: 55 }, quiet: null };
    const own = { cu: { rank: { early: 80, late: 3, full: 57 }, typical: { in: "07:52", out: "18:34" } }, doi: { share: { ...plain.share, latest: 1 } }, lacda: { share: { ...plain.share, overtime: 2 } }, soi: { quiet: base.quiet }, bao: { share: { ...plain.share, minutes: 7 } } }[key];
    return [`Nhân vật: ${PERSONAS[key].name}`, { ...plain, ...own, persona: { key, days: 87 } }];
  })),
};
