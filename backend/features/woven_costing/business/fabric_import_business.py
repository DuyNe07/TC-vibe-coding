"""UC-01 / UC-02: BR-230 Peace and WFX kept apart (2026-12-30, was BR-01), BR-02 codes, BR-04 yarns, BR-05 ratio check, BR-71 valid codes only."""

from decimal import Decimal

from backend.core.base import BaseBusiness, BaseEntity
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.constants import RATIO_TOLERANCE
from backend.features.woven_costing.models.enums import FabricSource, ImportResult
from backend.features.woven_costing.models.fabric import Fabric, FabricYarn
from backend.features.woven_costing.models.fabric_import import (
    FabricFileContent,
    FabricImportOutcome,
    FabricImportRow,
    FabricSourceCount,
    WeavingRecord,
    YarnRecord,
)
from backend.features.woven_costing.models.fabric_source import FILE_SOURCES, FabricSet, FabricSourceData

PRIORITY = (FabricSource.PEACE, FabricSource.WFX)


class FabricImportBusiness(BaseBusiness[FabricFileContent]):
    def __init__(self) -> None:
        self.fabric = FabricBusiness()

    def _group(
        self, files: list[FabricFileContent], errors: dict[str, str]
    ) -> tuple[
        dict[FabricSource, dict[str, tuple[WeavingRecord, str]]], dict[FabricSource, dict[str, list[YarnRecord]]]
    ]:
        """BR-02 on every row; rows grouped by system and clean code (invalid codes are reported, BR-71)."""
        specs: dict[FabricSource, dict[str, tuple[WeavingRecord, str]]] = {s: {} for s in PRIORITY}
        yarns: dict[FabricSource, dict[str, list[YarnRecord]]] = {s: {} for s in PRIORITY}
        for content in files:
            rows = content.weaving_rows if content.is_weaving else content.yarn_rows
            for row in rows:
                check = self.fabric.code_check(row.raw_code)
                if not check.ok:
                    errors.setdefault(row.raw_code.strip(), self.fabric.collect_violations(check)[0].message)
                    continue
                code, sy_item = self.fabric.clean_code(row.raw_code)
                if content.is_weaving and isinstance(row, WeavingRecord):
                    specs[content.system].setdefault(code, (row, sy_item))
                elif isinstance(row, YarnRecord):
                    yarns[content.system].setdefault(code, []).append(row)
        return specs, yarns

    def merge(self, files: list[FabricFileContent], stored: dict[str, FabricSet], user: str) -> FabricImportOutcome:
        """BR-230 (2026-12-30, replaces the merge of BR-01): a file only updates the data of its own source; specs and
        yarns of two sources are never mixed. Stored "Nhập tay" codes are overwritten by the files; stored codes missing
        from the files are kept. Existing warping loss is kept. The new / changed / unchanged counts are per code; each
        source has its own counts."""
        errors: dict[str, str] = {}
        specs, yarns = self._group(files, errors)
        yarn_files = {f.system for f in files if not f.is_weaving}
        codes = sorted(set().union(*[set(specs[s]) | set(yarns[s]) for s in PRIORITY]))
        outcome_rows: list[FabricImportRow] = []
        to_save: list[Fabric] = []
        sources_to_save: list[FabricSourceData] = []
        counts = dict.fromkeys(ImportResult, 0)
        by_source = {s: dict.fromkeys(ImportResult, 0) for s in FILE_SOURCES}
        for code in codes:
            old = stored.get(code)
            kept = {row.source: row for row in old.sources} if old is not None else {}
            now = dict(kept)
            results: dict[FabricSource, ImportResult] = {}
            code_rows: list[FabricImportRow] = []
            yarns_only: list[FabricSource] = []
            for system in FILE_SOURCES:
                if code not in specs[system] and code not in yarns[system]:
                    continue
                yarn_list = self.fabric.normalize_yarns(yarns[system].get(code, []))
                before = kept.get(system)
                if not yarn_list and system not in yarn_files and before is not None:
                    yarn_list = list(before.yarns)  # only the Weaving control file was loaded
                data = self._build(code, system, specs[system].get(code), yarn_list, before, old, user)
                if data is None:
                    yarns_only.append(system)
                    continue
                result, reason = self._compare(data, before, old)
                now[system] = data
                results[system] = result
                by_source[system][result] += 1
                if not data.yarns:
                    by_source[system][ImportResult.MISSING_YARN] += 1
                    reason = "; ".join(r for r in (reason, "Có thông số nhưng không có dòng sợi") if r)
                elif abs(data.ratio_total - Decimal(1)) > RATIO_TOLERANCE:
                    reason = "; ".join(r for r in (reason, f"Tổng tỷ lệ sợi = {data.ratio_total * 100:.2f}%") if r)
                code_rows.append(FabricImportRow(tcfno=code, fabric_name=data.fabric_name, source=system.value,
                                                 result=result if data.yarns else ImportResult.MISSING_YARN,
                                                 reason=reason))  # fmt: skip
            if not results:
                errors.setdefault(code, f"Mã vải {code} không có thông số (Weaving control) và chưa có trong dữ liệu.")
                continue
            if yarns_only:  # the other source has the code: its data is saved, this one has nothing to save
                text = (
                    f"{yarns_only[0].value} chỉ có dòng sợi, không có thông số nên không lưu bộ {yarns_only[0].value}"
                )
                last = code_rows[-1]
                code_rows[-1] = last.model_copy(update={"reason": "; ".join(r for r in (last.reason, text) if r)})
            outcome_rows += code_rows
            total = self._of_code(list(results.values()), old)
            counts[total] += 1
            if not any(row.yarns for row in now.values()):
                counts[ImportResult.MISSING_YARN] += 1
            touched = [s for s, result in results.items()
                       if result != ImportResult.UNCHANGED or not kept[s].from_file]  # fmt: skip
            if touched and old is not None and old.borrowed is not None and old.borrowed not in touched:
                touched.append(old.borrowed)  # the 4.1 row may change: its present data gets a row of its own
            sources_to_save += [now[s] for s in touched]
            if total != ImportResult.UNCHANGED:
                to_save.append(self._base(now, old, user))
        for raw, message in errors.items():
            outcome_rows.append(FabricImportRow(tcfno=raw, result=ImportResult.ERROR, reason=message))
        return FabricImportOutcome(
            to_save=to_save,
            sources_to_save=sources_to_save,
            rows=outcome_rows,
            source_counts=[
                FabricSourceCount(
                    source=s,
                    new_count=n[ImportResult.NEW],
                    changed_count=n[ImportResult.CHANGED],
                    unchanged_count=n[ImportResult.UNCHANGED],
                    missing_yarn_count=n[ImportResult.MISSING_YARN],
                )
                for s, n in by_source.items()
                if s in {f.system for f in files}
            ],
            new_count=counts[ImportResult.NEW],
            changed_count=counts[ImportResult.CHANGED],
            unchanged_count=counts[ImportResult.UNCHANGED],
            missing_yarn_count=counts[ImportResult.MISSING_YARN],
            error_count=len(errors),
        )

    def _of_code(self, results: list[ImportResult], old: FabricSet | None) -> ImportResult:
        """A code is new when it was not stored; adding the second source of a stored code changes the code."""
        if old is None:
            return ImportResult.NEW
        return ImportResult.UNCHANGED if set(results) == {ImportResult.UNCHANGED} else ImportResult.CHANGED

    def _base(self, now: dict[FabricSource, FabricSourceData], old: FabricSet | None, user: str) -> Fabric:
        """The 4.1 row: Peace first as before (a source without yarns only when the other has none either). It names the
        code in the lists and labels; costsheets read the data of their own source."""
        ranked = [now[s] for s in PRIORITY if s in now]
        chosen = next((row for row in ranked if row.yarns), ranked[0])
        values = {name: getattr(chosen, name) for name in Fabric.model_fields
                  if name not in BaseEntity.model_fields}  # fmt: skip
        values["updated_by"] = user
        return old.base.model_copy(update=values) if old is not None else Fabric(**values)

    def _build(
        self,
        code: str,
        system: FabricSource,
        spec_pair: tuple[WeavingRecord, str] | None,
        yarns: list[FabricYarn],
        before: FabricSourceData | None,
        old: FabricSet | None,
        user: str,
    ) -> FabricSourceData | None:
        """The data of one source: None when the file has only yarns and no specs of this source are stored."""
        if spec_pair is None:
            if before is not None:
                return before.model_copy(update={"yarns": yarns or before.yarns, "updated_by": user, "from_file": True})
            if old is None or not old.is_manual:
                return None
            manual = {k: v for k, v in dict(old.base).items() if k not in BaseEntity.model_fields}
            manual |= {"yarns": yarns or old.base.yarns, "source": system, "updated_by": user}
            return FabricSourceData(**manual, from_file=True)
        record, sy_item = spec_pair
        specs = record.specs
        if old is not None:
            specs = specs.model_copy(update={"warping_loss_rate": old.base.specs.warping_loss_rate})
        values = {
            "tcfno": code, "tcfno_raw": record.raw_code.strip()[:40], "sy_item": sy_item[:30],
            "fabric_name": (record.fabric_name or code)[:300], "structure": record.structure,
            "fabric_kind": record.fabric_kind, "tcfno_status": record.tcfno_status, "created_date": record.created_date,
            "in_charge": record.in_charge, "specs": specs, "source": system, "remark": record.remark[:500].strip(),
            "updated_by": user, "yarns": yarns, "from_file": True,
        }  # fmt: skip
        if before is not None:
            return before.model_copy(update=values)
        return FabricSourceData(**values)

    def _compare(
        self, data: FabricSourceData, before: FabricSourceData | None, old: FabricSet | None
    ) -> tuple[ImportResult, str]:
        if before is None:
            if old is not None and old.is_manual:
                return ImportResult.CHANGED, "Mã nhập tay được thay bằng dữ liệu file"
            return ImportResult.NEW, ""
        keys = ("fabric_name", "specs", "yarns", "source", "structure", "fabric_kind", "tcfno_status", "remark")
        changed = any(getattr(data, k) != getattr(before, k) for k in keys)
        return (ImportResult.CHANGED if changed else ImportResult.UNCHANGED), ""
