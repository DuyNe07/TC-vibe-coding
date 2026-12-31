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
  rank: { early: 8, late: 31 }, // top x % of the company
  overtime: { hours: 64 },
  buddy: { name: "Trần Quốc Bảo", gapIn: 1, gapOut: 2 }, // minutes; null when nobody matches
  team: {
    name: "Tổ Kế hoạch", teams: 42, size: 11,
    rank: { early: 3, full: 5, late: 17 }, // place of the team among all teams
    best: {
      full: { name: "Lê Thu Hà", value: "243 ngày" },
      early: { name: "Phạm Đức Long", value: "06:58" },
      late: { name: "Trần Quốc Bảo", value: "18:21" },
      hard: { name: "Đỗ Khánh Linh", value: "2.214 giờ" },
      lazy: { name: "Vũ Hoàng Nam", value: "7,6 giờ" },
    },
    me: { early: 2, full: 3, hours: 4 }, // my place in the team
  },
  company: { hours: 9412680 },
  holidays: { days: 11, list: [{ name: "Tết Dương lịch", days: 1 }, { name: "Tết Nguyên đán", days: 5 }, { name: "Giỗ Tổ Hùng Vương", days: 1 }, { name: "30/4 và 1/5", days: 2 }, { name: "Quốc khánh", days: 2 }] },
};

const WRAPPED_MOCKS = {
  "Có tăng ca": base,
  "Không tăng ca": { ...base, name: "Lê Thu Hà", overtime: { hours: 0 }, persona: { key: "meo", days: 228 }, closeCall: { seconds: 185, time: "07:56:55", shift: "08:00", date: "2026-03-19" }, earliest: { ...base.earliest, before: 0 }, latest: { time: "17:32", date: "2026-06-05", after: 412 }, rank: { early: 46, late: 93 },
    team: { ...base.team, best: { ...base.team.best, full: { ...base.team.best.full, me: true } }, me: { early: 7, full: 1, hours: 6 } } },
  "Tên dài, số lớn, không nghỉ phép": { ...base, name: "Nguyễn Hoàng Phương Nghiêng", workedDays: 250, days: mockDays({ short: 40, missing: 400 }), persona: { key: "ong", days: 198 }, lucky: { time: "06:05", times: 104 }, quiz: ["Nguyễn Trần Bảo Châu Uyên Phương", "Lê Vũ"], streak: { days: 142, from: "2026-01-05", to: "2026-08-04" }, leave: null, overtime: { hours: 287.5 }, rank: { early: 0.5, late: 100 },
    buddy: { name: "Trương Nguyễn Hoàng Khương Duy", gapIn: 0, gapOut: 0 }, company: { hours: 12904155 },
    team: { ...base.team, name: "Tổ Kiểm tra chất lượng thành phẩm", teams: 118, size: 38, rank: { early: 1, full: 118, late: 64 }, me: { early: 38, full: 1, hours: 20 },
      best: { ...base.team.best, hard: { name: "Trương Nguyễn Hoàng Khương Duy", value: "2.914 giờ" } } } },
  "Mới vào làm": { ...base, name: "Hồ An", workedDays: 13, days: mockDays({ from: "2026-12-14", leave: [["2026-12-24", "2026-12-24"]] }), closeCall: null, lucky: { time: "07:58", times: 2 }, weekdays: ["07:50", "07:50", "07:50", "07:50", "07:50"], persona: { key: "tho", days: 9 }, streak: { days: 1, from: "2026-12-14", to: "2026-12-14" }, leave: { days: 1, from: "2026-12-24", to: "2026-12-24" }, overtime: { hours: 1.5 }, buddy: null,
    team: { ...base.team, teams: 6, size: 3, rank: { early: 1, full: 6, late: 2 }, me: { early: 1, full: 3, hours: 3 } } },
  "Cú Đêm": { ...base, name: "Trần Quốc Bảo", persona: { key: "cu", days: 163 } },
  "Đồng Hồ Sống": { ...base, name: "Đỗ Khánh Linh", persona: { key: "dongho", days: 187 } },
};
