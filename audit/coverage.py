# Pure unit and Course Outcome (CO) coverage balance checks against syllabus.
# Computes marks-based coverage percentages and emits UNIT_GAP and CO_GAP flags.

from audit.config import UNIT_FAIR_MAX_PCT, UNIT_FAIR_MIN_PCT
from parser.models import Flag, Question, Syllabus


def _compute_unit_coverage(
    questions: list[Question],
    syllabus: Syllabus | None,
    total_marks: float,
) -> tuple[dict[str, float], dict[int, float]]:
    """Compute unit coverage percentages and extract optional syllabus weightages."""
    unit_marks: dict[int, float] = {}
    weightages: dict[int, float] = {}
    if syllabus is not None:
        for su in syllabus.units:
            unit_marks.setdefault(su.unit, 0.0)
            if su.weightage_pct is not None:
                weightages[su.unit] = float(su.weightage_pct)

    for q in questions:
        if q.unit is not None:
            unit_marks[q.unit] = unit_marks.get(q.unit, 0.0) + float(q.marks)

    unit_pct = {
        str(u): round(unit_marks[u] / total_marks * 100, 2) if total_marks > 0 else 0.0
        for u in sorted(unit_marks)
    }
    return unit_pct, weightages


def _compute_co_coverage(
    questions: list[Question],
    syllabus: Syllabus | None,
    total_marks: float,
) -> dict[str, float]:
    """Compute CO coverage percentages, splitting multi-CO question marks evenly."""
    co_marks: dict[str, float] = {}
    if syllabus is not None:
        for sc in syllabus.cos:
            co_marks.setdefault(sc.co, 0.0)

    for q in questions:
        if not q.co:
            continue
        share = float(q.marks) / len(q.co)
        for co_name in q.co:
            co_marks[co_name] = co_marks.get(co_name, 0.0) + share

    if syllabus is not None:
        ordered = [sc.co for sc in syllabus.cos if sc.co in co_marks]
        seen = set(ordered)
        ordered.extend(sorted(k for k in co_marks if k not in seen))
    else:
        ordered = sorted(co_marks.keys())

    return {
        co: round(co_marks[co] / total_marks * 100, 2) if total_marks > 0 else 0.0
        for co in ordered
    }


def _unit_flag(unit_no: int, pct: float, expected: float | None) -> Flag | None:
    """Return a UNIT_GAP Flag if a single unit is missing or imbalanced."""
    if pct == 0.0:
        return Flag(
            type="UNIT_GAP",
            q_no=f"Unit {unit_no}",
            severity="high",
            message=f"Unit {unit_no} has 0.0% coverage in the paper",
            evidence={"unit": unit_no, "coverage_pct": pct},
        )
    if expected is not None:
        if abs(pct - expected) > 15.0:
            return Flag(
                type="UNIT_GAP",
                q_no=f"Unit {unit_no}",
                severity="medium",
                message=(
                    f"Unit {unit_no} coverage ({pct:.1f}%) differs from "
                    f"syllabus weightage ({expected:.1f}%)"
                ),
                evidence={
                    "unit": unit_no,
                    "coverage_pct": pct,
                    "weightage_pct": expected,
                },
            )
        return None
    if pct < UNIT_FAIR_MIN_PCT:
        return Flag(
            type="UNIT_GAP",
            q_no=f"Unit {unit_no}",
            severity="low",
            message=f"Unit {unit_no} coverage ({pct:.1f}%) is below {UNIT_FAIR_MIN_PCT:.0f}%",
            evidence={"unit": unit_no, "coverage_pct": pct, "min_pct": UNIT_FAIR_MIN_PCT},
        )
    if pct > UNIT_FAIR_MAX_PCT:
        return Flag(
            type="UNIT_GAP",
            q_no=f"Unit {unit_no}",
            severity="medium",
            message=f"Unit {unit_no} coverage ({pct:.1f}%) exceeds {UNIT_FAIR_MAX_PCT:.0f}%",
            evidence={"unit": unit_no, "coverage_pct": pct, "max_pct": UNIT_FAIR_MAX_PCT},
        )
    return None


def _build_co_flags(co_pct: dict[str, float]) -> list[Flag]:
    """Create CO_GAP flags for any CO with 0.0% coverage."""
    return [
        Flag(
            type="CO_GAP",
            q_no=co_name,
            severity="high",
            message=f"{co_name} has 0.0% coverage in the paper",
            evidence={"co": co_name, "coverage_pct": pct},
        )
        for co_name, pct in co_pct.items()
        if pct == 0.0
    ]


def check_coverage(
    questions: list[Question],
    syllabus: Syllabus | None = None,
) -> tuple[dict[str, float], dict[str, float], list[Flag]]:
    """Compute unit & CO coverage percentages and emit gap/imbalance flags."""
    total_marks = float(sum(q.marks for q in questions))
    unit_pct, weightages = _compute_unit_coverage(questions, syllabus, total_marks)
    co_pct = _compute_co_coverage(questions, syllabus, total_marks)
    unit_flags = [
        flag
        for unit_key, pct in unit_pct.items()
        if (flag := _unit_flag(int(unit_key), pct, weightages.get(int(unit_key)))) is not None
    ]
    return unit_pct, co_pct, unit_flags + _build_co_flags(co_pct)
