"""BR-177 / BR-182 / BR-178 on the screens: the English text of a Vietnamese text, from the approved dictionary the
backend gives (``get_translations``). Same matching as the backend (``translation_business``): a fixed text, or a pattern
with ``{...}`` values ("Đã lưu {n} dòng." matches "Đã lưu 12 dòng."). A text found nowhere stays Vietnamese."""

import re
from dataclasses import dataclass
from functools import lru_cache

# invisible mark in front of a number already written the English way, so "17,000" is never read again as the
# Vietnamese 17,000 (= 17.000); taken off just before the text is drawn
DONE = "\u2060"
VN_NUMBER = re.compile(
    r"(?<![\w.,/\u2060-])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\w/-])|(?<![\w.,/\u2060-])-?\d+,\d+(?![\w/-]|,\d)"
)
VIETNAMESE = re.compile("[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE)
MIN_LITERAL = 3
# marks around a label: "**…**", "Khách hàng :red[\*]", "↩️ Bị trả lại (3)", "Tổng: 12"
DECORATIONS = (
    re.compile(r"(?P<pre>\*\*)(?P<core>.+?)(?P<post>\*\*)", re.DOTALL),
    re.compile(r"(?P<pre>)(?P<core>.+?)(?P<post> :red\[\\\*\])"),
    re.compile(r"(?P<pre>[^\w\s(\[\"'*:]+\s+)(?P<core>.+)(?P<post>)", re.DOTALL),
    re.compile(r"(?P<pre>)(?P<core>.+?)(?P<post>\s*\([\d.,/ \u2060]+\))"),
    re.compile(r"(?P<pre>)(?P<core>.+?)(?P<post>:\s*[\d.,%\u2060]*)"),
)


@dataclass(frozen=True)
class _Pattern:
    regex: re.Pattern[str]
    names: tuple[str, ...]
    english: str
    anchor: str
    weight: int
    separators: tuple[str, ...]  # text between value i and i+1 when side by side ("{label} {word}"), else ""


@dataclass(frozen=True)
class Catalog:
    fixed: dict[str, str]
    patterns: tuple[_Pattern, ...]
    prefixes: tuple[tuple[str, str], ...]


def split_pattern(text: str) -> list[tuple[bool, str]]:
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
    return _Pattern(re.compile(body, re.DOTALL), names, en, max(fixed, key=len), weight, _separators(parts))


def _separators(parts: list[tuple[bool, str]]) -> tuple[str, ...]:
    found = []
    for i, (is_value, _) in enumerate(parts):
        if not is_value:
            continue
        nxt = parts[i + 1 : i + 3]
        ambiguous = len(nxt) == 2 and not nxt[0][0] and nxt[1][0] and not any(ch.isalpha() for ch in nxt[0][1])
        found.append(nxt[0][1] if ambiguous else "")
    return tuple(found)


def _splits(groups: list[str], separators: tuple[str, ...]) -> list[list[str]]:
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


def build_catalog(texts: dict[str, str]) -> Catalog:
    patterns, fixed = [], {}
    for vi, en in texts.items():
        pattern = _compile(vi, en) if "{" in vi else None
        if pattern is not None:
            patterns.append(pattern)
        else:
            fixed[vi] = en
    prefixes = sorted(((vi, en + " ") for vi, en in fixed.items() if len(vi) >= 6 and vi.endswith(":")),
                      key=lambda pair: -len(pair[0]))  # fmt: skip
    return Catalog(fixed, tuple(sorted(patterns, key=lambda p: -p.weight)), tuple(prefixes))


def english_number(text: str) -> str:
    """BR-178: 25.860,50 -> 25,860.50 inside a text."""
    return VN_NUMBER.sub(lambda m: m.group(0).replace(".", "_").replace(",", ".").replace("_", ","), text)


def done_number(text: str) -> str:
    """The number in the English way, marked as done ("17.000" -> DONE + "17,000", the mark after a minus sign)."""
    number = english_number(text)
    return f"-{DONE}{number[1:]}" if number.startswith("-") and len(number) > 1 else f"{DONE}{number}"


class Translator:
    def __init__(self, catalog: Catalog) -> None:
        self.catalog = catalog
        self.english = lru_cache(maxsize=20_000)(self._english)

    def _english(self, value: str) -> str:
        """Fixed text -> a pattern whose values are all understood -> the text piece by piece -> any pattern."""
        fixed = self._fixed(value)
        if fixed is not None:
            return fixed
        clean, rough = self._match(value, 0)
        if clean is not None:
            return clean
        pieces = self._pieces(value)
        if pieces != value or rough is not None:
            return pieces if pieces != value else rough or value
        return value if VIETNAMESE.search(value) else english_number(value)  # "20,0%", "25.860 VND"

    def _fixed(self, value: str) -> str | None:
        core = value.strip()
        if core in self.catalog.fixed:
            return value[: len(value) - len(value.lstrip())] + self.catalog.fixed[core] + value[len(value.rstrip()) :]
        return english_number(value) if VN_NUMBER.fullmatch(core) else None

    def _match(self, value: str, depth: int) -> tuple[str | None, str | None]:
        """(first pattern whose values hold no Vietnamese left, first pattern at all)."""
        rough = None
        for pattern in self.catalog.patterns:
            if pattern.anchor not in value or (match := pattern.regex.fullmatch(value)) is None:
                continue
            splits = _splits(list(match.groups()), pattern.separators)
            text, dirty = min((self._filled(pattern, g, depth) for g in splits), key=lambda found: found[1])
            if not dirty:
                return text, rough or text
            rough = rough or text
        return None, rough

    def _filled(self, pattern: _Pattern, groups: list[str], depth: int) -> tuple[str, int]:
        """The English text and how many values still hold Vietnamese (names typed by the users always do)."""
        values: dict[str, str] = {}
        for name, captured in zip(pattern.names, groups, strict=True):
            values.setdefault(name, self._value(captured, depth))
        text = "".join(values.get(t, "") if is_value else t for is_value, t in split_pattern(pattern.english))
        return text, sum(1 for v in values.values() if VIETNAMESE.search(v))

    def _value(self, captured: str, depth: int) -> str:
        """A value inside a pattern: a list value / label is translated, numbers the English way, the rest (names,
        notes typed by the users) stays as it is."""
        if not captured.strip():
            return captured
        fixed = self._fixed(captured)
        if fixed is not None:
            return fixed
        if depth < 2:
            clean, _ = self._match(captured, depth + 1)
            if clean is not None:
                return clean
        if ", " in captured:
            return ", ".join(self.catalog.fixed.get(p, english_number(p)) for p in captured.split(", "))
        return english_number(captured)

    def _pieces(self, value: str) -> str:
        for decoration in DECORATIONS:
            match = decoration.fullmatch(value)
            if match and match.group("core") != value:
                core = self.english(match.group("core"))
                if core != match.group("core"):
                    return match.group("pre") + core + english_number(match.group("post"))
        for glue in ("\n", "; ", " · "):
            if glue in value:
                return glue.join(self.english(piece) for piece in value.split(glue))
        for vi, en in self.catalog.prefixes:
            if value.startswith(vi) and len(value) > len(vi):
                rest = value[len(vi) :]
                done = self._value(rest.lstrip(), 0)
                if done != rest.lstrip() or not VIETNAMESE.search(rest):
                    return en.rstrip() + " " + done
                break
        return value
