"""BR-177 / BR-182 the English text of a Vietnamese text of the app (dictionary approved by the users), BR-178 English
numbers. Only how a text is shown changes: stored values, codes, numbers and rules never depend on the language.

A dictionary entry is either a fixed text or a pattern with ``{...}`` values filled in at run time (same ``{...}`` on
both sides): "Đã lưu {n} dòng." matches "Đã lưu 12 dòng." and gives "Saved 12 rows.". A text found nowhere stays
Vietnamese (BR-182), never empty. The screens use the same matching (frontend component ``i18n_text``)."""

import re
from collections.abc import Callable
from functools import lru_cache

from backend.core.base import BaseBusiness
from backend.features.woven_costing.business.translation_texts import EN_TEXTS
from backend.features.woven_costing.models.user_language import AppLanguage

# Vietnamese numbers: 25.860 / 25.860,50 / 18,46 -> 25,860 / 25,860.50 / 18.46 (BR-178)
VN_NUMBER = re.compile(r"(?<![\w.,/-])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\w/-])|(?<![\w.,/-])-?\d+,\d+(?![\w/-]|,\d)")
VIETNAMESE = re.compile("[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE)
MIN_LITERAL = 3  # a pattern needs at least this many fixed letters, so "{a} {b}" never swallows every text
# marks around a label: "**…**", "↩️ Bị trả lại (3)", "Tổng: 12"
DECORATIONS = (
    re.compile(r"(?P<pre>\*\*)(?P<core>.+?)(?P<post>\*\*)", re.DOTALL),
    re.compile(r"(?P<pre>[^\w\s(\[\"'*:]+\s+)(?P<core>.+)(?P<post>)", re.DOTALL),
    re.compile(r"(?P<pre>)(?P<core>.+?)(?P<post>\s*\([\d.,/ ]+\))"),
    re.compile(r"(?P<pre>)(?P<core>.+?)(?P<post>:\s*[\d.,%]*)"),
)
# a pattern: (regex, the {...} of each group in order, English text, longest fixed piece (quick test before the
# regex), number of fixed letters (the most precise pattern wins), text between value i and value i+1 when only
# spaces / punctuation separate them ("" otherwise))
_Pattern = tuple[re.Pattern[str], tuple[str, ...], str, str, int, tuple[str, ...]]


def split_pattern(text: str) -> list[tuple[bool, str]]:
    """``"Đã lưu {len(rows)} dòng"`` -> [(False, "Đã lưu "), (True, "len(rows)"), (False, " dòng")]."""
    parts: list[tuple[bool, str]] = []
    literal: list[str] = []
    i = 0
    while i < len(text):
        if text[i] == "{":
            depth, j, quote = 1, i + 1, ""
            while j < len(text) and depth:
                c = text[j]
                if quote:
                    quote = "" if c == quote else quote
                elif c in "'\"":
                    quote = c
                elif c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                j += 1
            if not depth:
                parts.append((False, "".join(literal)))
                literal = []
                parts.append((True, text[i + 1 : j - 1]))
                i = j
                continue
        literal.append(text[i])
        i += 1
    parts.append((False, "".join(literal)))
    return [p for p in parts if p[0] or p[1]]


def _compile(vi: str, en: str) -> _Pattern | None:
    parts = split_pattern(vi)
    names = tuple(text for is_value, text in parts if is_value)
    fixed = [text for is_value, text in parts if not is_value]
    weight = sum(ch.isalpha() for ch in "".join(fixed))
    english_names = {text for is_value, text in split_pattern(en) if is_value}
    if not names or weight < MIN_LITERAL or english_names - set(names):
        return None
    body = "".join("(.*?)" if is_value else re.escape(text) for is_value, text in parts)
    return re.compile(body, re.DOTALL), names, en, max(fixed, key=len), weight, _separators(parts)


def _separators(parts: list[tuple[bool, str]]) -> tuple[str, ...]:
    """Between two values side by side ("{label} {word}") the split is ambiguous: keep the text between them."""
    found = []
    for i, (is_value, _) in enumerate(parts):
        if not is_value:
            continue
        nxt = parts[i + 1 : i + 3]
        if len(nxt) == 2 and not nxt[0][0] and nxt[1][0] and not any(ch.isalpha() for ch in nxt[0][1]):
            found.append(nxt[0][1])
        elif nxt and nxt[0][0]:
            found.append("")
        else:
            found.append("")
    return tuple(found)


@lru_cache(maxsize=1)
def _catalog() -> tuple[dict[str, str], tuple[_Pattern, ...], tuple[tuple[str, str], ...]]:
    fixed: dict[str, str] = {}
    patterns: list[_Pattern] = []
    for vi, en in EN_TEXTS.items():
        pattern = _compile(vi.strip(), en.strip()) if "{" in vi else None
        if pattern is not None:
            patterns.append(pattern)
        else:
            fixed[vi.strip()] = en.strip()
    prefixes = sorted(
        ((vi, en) for vi, en in fixed.items() if len(vi) >= 6 and vi.endswith(":")), key=lambda p: -len(p[0])
    )
    return fixed, tuple(sorted(patterns, key=lambda p: -p[4])), tuple(prefixes)


def english_number(text: str) -> str:
    """BR-178: Vietnamese numbers inside a text written the English way."""
    return VN_NUMBER.sub(lambda m: m.group(0).replace(".", "_").replace(",", ".").replace("_", ","), text)


class TranslationBusiness(BaseBusiness[str]):
    """The text of the app in a language (BR-177). Tiếng Việt: every text unchanged."""

    def __init__(self, language: AppLanguage | str = AppLanguage.VI) -> None:
        self.language = AppLanguage(language) if language in set(AppLanguage) else AppLanguage.VI

    @property
    def english(self) -> bool:
        return self.language == AppLanguage.EN

    def text(self, value: str) -> str:
        return _english(value) if self.english and isinstance(value, str) and value else value

    def translator(self) -> Callable[[str], str]:
        return self.text

    def number(self, text: str) -> str:
        return english_number(text) if self.english else text


@lru_cache(maxsize=20_000)
def _english(value: str) -> str:
    """Fixed text -> a pattern whose values are all understood -> the text piece by piece -> any pattern."""
    fixed = _fixed(value)
    if fixed is not None:
        return fixed
    clean, rough = _match(value, 0)
    if clean is not None:
        return clean
    pieces = _pieces(value)
    if pieces != value or rough is not None:
        return pieces if pieces != value else rough or value
    return value if VIETNAMESE.search(value) else english_number(value)  # "20,0%", "25.860 USD"


def _fixed(value: str) -> str | None:
    texts = _catalog()[0]
    core = value.strip()
    if core in texts:
        return value[: len(value) - len(value.lstrip())] + texts[core] + value[len(value.rstrip()) :]
    return english_number(value) if VN_NUMBER.fullmatch(core) else None


def _match(value: str, depth: int) -> tuple[str | None, str | None]:
    """(first pattern whose values hold no Vietnamese left, first pattern at all)."""
    rough = None
    for regex, names, english, anchor, _, separators in _catalog()[1]:
        if anchor not in value or (match := regex.fullmatch(value)) is None:
            continue
        # the split leaving the fewest Vietnamese values (names typed by the users always stay Vietnamese)
        text, dirty = min((_filled(names, g, english, depth) for g in _splits(list(match.groups()), separators)),
                          key=lambda found: found[1])  # fmt: skip
        if not dirty:
            return text, rough or text
        rough = rough or text
    return None, rough


def _splits(groups: list[str], separators: tuple[str, ...]) -> list[list[str]]:
    """The regex split first, then every other place two side-by-side values could be split."""
    found = [groups]
    for i, separator in enumerate(separators):
        if not separator or i + 1 >= len(groups):
            continue
        joined = groups[i] + separator + groups[i + 1]
        start = 0
        while (k := joined.find(separator, start)) != -1:
            found.append([*groups[:i], joined[:k], joined[k + len(separator) :], *groups[i + 2 :]])
            start = k + 1
    return found


def _filled(names: tuple[str, ...], groups: list[str], english: str, depth: int) -> tuple[str, int]:
    values: dict[str, str] = {}
    for name, captured in zip(names, groups, strict=True):
        values.setdefault(name, _value(captured, depth))
    text = "".join(values.get(t, "") if is_value else t for is_value, t in split_pattern(english))
    return text, sum(1 for v in values.values() if VIETNAMESE.search(v))


def _value(captured: str, depth: int) -> str:
    """A value inside a pattern: a list value / label is translated ("Nháp" -> "Draft"), numbers the English way,
    anything typed by the users (names, notes, reasons) stays as it is."""
    if not captured.strip():
        return captured
    fixed = _fixed(captured)
    if fixed is not None:
        return fixed
    if depth < 2:
        clean, _ = _match(captured, depth + 1)
        if clean is not None:
            return clean
    if ", " in captured:
        return ", ".join(_catalog()[0].get(p, english_number(p)) for p in captured.split(", "))
    return english_number(captured)


def _pieces(value: str) -> str:
    """Marks around a label, texts glued from several sentences, a known sentence start + values."""
    for decoration in DECORATIONS:
        match = decoration.fullmatch(value)
        if match and match.group("core") != value:
            core = _english(match.group("core"))
            if core != match.group("core"):
                return match.group("pre") + core + english_number(match.group("post"))
    for glue in ("\n", "; ", " · "):
        if glue in value:
            return glue.join(_english(piece) for piece in value.split(glue))
    for vi, en in _catalog()[2]:
        if value.startswith(vi) and len(value) > len(vi):
            rest = value[len(vi) :].lstrip()
            done = _value(rest, 0)
            if done != rest or not VIETNAMESE.search(rest):  # never half English, half Vietnamese
                return f"{en} {done}"
            break
    return value
