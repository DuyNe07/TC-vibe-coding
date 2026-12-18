"""Extension 2026-11-30: dyeing process reference of the plant (F-10) - BR-106 file, BR-107 lookup, BR-108 stage
names, BR-109 stages to add to the costsheet / dyeing job line."""

import re
from collections import Counter

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.constants import (
    ARTICLE_PREFIX_LENGTH,
    MAX_OUTSOURCING,
    MAX_PROCESS_REFERENCES,
    MAX_TCDN_FEATURES,
    MAX_TCDN_STAGES,
    PROCESS_FEATURES,
    PROCESS_NUMBERED_STAGES,
    PROCESS_OUTSOURCING,
    PROCESS_STAGE_NAMES,
)
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet_input import NamedCost, TcdnOutsourcing, TcdnStageInput
from backend.features.woven_costing.models.process_reference import (
    MappedStage,
    ProcessReference,
    ProcessRefFileContent,
    ProcessRefRow,
    StageKind,
    StageSuggestion,
)

NO_REFERENCE = "Chưa có quy trình của ngành cho mã này."
NOTHING_TO_ADD = "Không có công đoạn nào cần thêm."
_PLANT_SPLIT = re.compile(r"\s+-\s+")  # "Pre-Setting" keeps its hyphen
_NUMBER = re.compile(r"^(.*?)\s+(\d+)$")
_COMPOUND = ("Kiểm Hàng-Đóng Gói",)  # app stage names holding a hyphen (the standard chain is split on "-")


def _key(value: str) -> str:
    return " ".join(value.lower().split())


def _code(value: str) -> str:
    return "".join(value.upper().split())


# fix 2026-12-18: the stage a WR feature (TCDN "W/R (C6)", "NON-PFC (C0)"...) stands for when compared with a process
WR_STAGE = "WR"


def stage_key(name: str) -> str:
    """Compare app stage names: case, spaces and a trailing " 1" ignored (Ageing room 1 = Ageing room)."""
    key = _key(name)
    return key[:-2] if key.endswith(" 1") else key


class ProcessFileRule(BaseBusinessRule[Check]):
    code = "BR-106"
    message = "File quy trình ngành không có sheet nào đủ cột ArticleName và Proces."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class ProcessRefBusiness(BaseBusiness[ProcessRefFileContent]):
    # ---- BR-109 messages ----------------------------------------------------------------------------------------
    @staticmethod
    def suggestion_message(result: StageSuggestion) -> str:
        parts = []
        if result.added:
            parts.append(
                f"Đã thêm {len(result.added)} công đoạn từ Process reference: {', '.join(result.added)}. "
                "Kiểm tra lại trước khi lưu."
            )
        else:
            parts.append(NOTHING_TO_ADD)
        if result.not_added:
            parts.append(
                f"Không thêm được (không có định mức riêng hoặc chưa ghép được tên): {', '.join(result.not_added)}."
            )
        if result.over_limit:
            parts.append(f"Vượt số dòng tối đa, chưa thêm: {', '.join(result.over_limit)}.")
        return " ".join(parts)

    # ---- BR-106 -----------------------------------------------------------------------------------------------
    def ensure_file(self, content: ProcessRefFileContent) -> None:
        ProcessFileRule().check(Check(ok=bool(content.sheets), text=content.file_name))

    # ---- BR-108 -----------------------------------------------------------------------------------------------
    def map_stage(self, source: str) -> MappedStage:
        raw = source.strip()
        key = _key(raw)
        match = _NUMBER.match(key)
        base, number = (match.group(1), int(match.group(2))) if match else (key, 0)
        if base in PROCESS_NUMBERED_STAGES:
            name = PROCESS_NUMBERED_STAGES[base]
            if name == "Suse":
                return MappedStage(source=raw, name=f"Suse {number or 1}")
            return MappedStage(source=raw, name=f"{name} {number}" if number >= 2 else name)
        for table, kind in ((PROCESS_FEATURES, StageKind.FEATURE), (PROCESS_OUTSOURCING, StageKind.OUTSOURCING)):
            if base in table:
                return MappedStage(source=raw, name=table[base], kind=kind)
        if base in PROCESS_STAGE_NAMES:
            return MappedStage(source=raw, name=PROCESS_STAGE_NAMES[base])  # "Coating 2" = Coating once more
        if key in PROCESS_STAGE_NAMES:
            return MappedStage(source=raw, name=PROCESS_STAGE_NAMES[key])
        return MappedStage(source=raw, name=raw, kind=StageKind.UNKNOWN)

    def map_process(self, process: str) -> list[MappedStage]:
        return [self.map_stage(part) for part in _PLANT_SPLIT.split(process.strip()) if part.strip()]

    def unmapped(self, processes: list[str]) -> list[str]:
        names = {m.source for p in set(processes) for m in self.map_process(p) if m.kind == StageKind.UNKNOWN}
        return sorted(names, key=str.lower)

    # ---- BR-107 -----------------------------------------------------------------------------------------------
    def find(
        self, rows: list[ProcessRefRow], code: str, oc_no: str = "", by_prefix: bool = False
    ) -> list[ProcessReference]:
        """Costsheet (``by_prefix``): fabric code = article, or = its first 10 characters. Dyeing job line: item code =
        article. An OC of the article equal to ``oc_no`` -> only that process; otherwise the distinct processes,
        latest first, at most 5."""
        wanted = _code(code)
        if not wanted:
            return []

        def matches(article: str) -> bool:
            value = _code(article)
            return value == wanted or (
                by_prefix and len(value) > ARTICLE_PREFIX_LENGTH and value[:ARTICLE_PREFIX_LENGTH] == wanted
            )

        found = [r for r in rows if matches(r.article)]
        if not found:
            return []
        latest_first = sorted(found, key=lambda r: (r.process_date is not None, r.process_date), reverse=True)
        oc = _code(oc_no)
        if oc:
            same = [r for r in latest_first if _code(r.oc_no) == oc]
            if same:
                top = same[0]
                return [ProcessReference(process=top.process, oc_no=top.oc_no, process_date=top.process_date,
                                         count=len(same), matched_oc=True)]  # fmt: skip
        counts = Counter(r.process for r in found)
        shown: list[ProcessReference] = []
        for r in latest_first:
            if any(s.process == r.process for s in shown):
                continue
            shown.append(ProcessReference(process=r.process, oc_no=r.oc_no, process_date=r.process_date,
                                          count=counts[r.process]))  # fmt: skip
            if len(shown) == MAX_PROCESS_REFERENCES:
                break
        return shown

    # ---- BR-109 -----------------------------------------------------------------------------------------------
    @staticmethod
    def _standard_keys(chain: str) -> Counter[str]:
        parts = [p.strip() for p in chain.split("-") if p.strip()]
        merged: list[str] = []
        i = 0
        while i < len(parts):
            pair = f"{parts[i]}-{parts[i + 1]}" if i + 1 < len(parts) else ""
            if pair and any(stage_key(pair) == stage_key(c) for c in _COMPOUND):
                merged.append(pair)
                i += 2
            else:
                merged.append(parts[i])
                i += 1
        return Counter(stage_key(p) for p in merged)

    def suggest(
        self,
        process: str,
        standard_chain: str,
        stage_options: list[str],
        stages: list[TcdnStageInput],
        features: list[NamedCost],
        outsourcing: list[TcdnOutsourcing],
        job: bool,
    ) -> StageSuggestion:
        standard = self._standard_keys(standard_chain)
        options = {stage_key(o): o for o in stage_options}
        needed: Counter[str] = Counter()
        order: list[str] = []
        not_added: list[str] = []
        new_features = list(features)
        new_outsourcing = list(outsourcing)
        added: list[str] = []
        over: list[str] = []

        def note(name: str) -> None:
            if name not in not_added:
                not_added.append(name)

        for stage in self.map_process(process):
            if stage.kind == StageKind.FEATURE:
                if not any(_key(f.name) == _key(stage.name) for f in new_features):
                    if len(new_features) < MAX_TCDN_FEATURES:
                        new_features.append(NamedCost(name=stage.name))
                        added.append(stage.name)
                    else:
                        over.append(stage.name)
                continue
            if stage.kind == StageKind.OUTSOURCING:
                if job:
                    note(stage.name)
                elif not any(_key(o.name) == _key(stage.name) for o in new_outsourcing):
                    if len(new_outsourcing) < MAX_OUTSOURCING:
                        new_outsourcing.append(TcdnOutsourcing(name=stage.name))
                        added.append(stage.name)
                    else:
                        over.append(stage.name)
                continue
            if stage.kind == StageKind.UNKNOWN:
                note(stage.source)
                continue
            key = stage_key(stage.name)
            if standard[key] > 0:
                standard[key] -= 1
                continue
            if key not in options:
                if key not in standard:  # a standard step repeated (Drying + Tenter = Dry twice): no own price, skip
                    note(stage.name)
                continue
            if key not in needed:
                order.append(key)
            needed[key] += 1

        rows = [s.model_copy() for s in stages]

        def have(key: str) -> int:
            return sum((1 + s.repeat_count) if job else 1 for s in rows if stage_key(s.name) == key)

        for key in order:
            missing = needed[key] - have(key)
            name = options[key]
            if missing <= 0:
                continue
            if job:
                index = next((i for i, s in enumerate(rows) if stage_key(s.name) == key), None)
                if index is not None:
                    rows[index] = rows[index].model_copy(update={"repeat_count": rows[index].repeat_count + missing})
                    added.extend([name] * missing)
                elif len(rows) < MAX_TCDN_STAGES:
                    rows.append(TcdnStageInput(name=name, repeat_count=missing - 1))
                    added.extend([name] * missing)
                else:
                    over.append(name)
                continue
            for _ in range(missing):
                if len(rows) >= MAX_TCDN_STAGES:
                    over.append(name)
                    continue
                rows.append(TcdnStageInput(name=name))
                added.append(name)
        return StageSuggestion(
            extra_stages=rows,
            special_features=new_features,
            outsourcing_lines=new_outsourcing,
            added=added,
            not_added=not_added,
            over_limit=over,
        )
