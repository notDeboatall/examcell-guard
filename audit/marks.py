# Pure mark-sum verification for parsed exam questions and sub-parts.
# Detects mismatches between parent question marks and the sum of sub-part marks.

from parser.models import Flag, Question


def check_marks(questions: list[Question]) -> tuple[int, list[Flag]]:
    """Verify sum(sub_parts.marks) == q.marks for each question with sub-parts."""
    mark_errors = 0
    flags: list[Flag] = []
    for q in questions:
        if not q.sub_parts:
            continue
        sub_sum = sum(sp.marks for sp in q.sub_parts)
        if abs(sub_sum - q.marks) > 1e-6:
            mark_errors += 1
            flags.append(
                Flag(
                    type="MARK_SUM",
                    q_no=q.q_no,
                    severity="high",
                    message=(
                        f"Question {q.q_no} marks ({q.marks}) do not match "
                        f"sub-parts sum ({sub_sum})"
                    ),
                    evidence={
                        "expected_marks": q.marks,
                        "sub_parts_sum": sub_sum,
                    },
                )
            )
    return mark_errors, flags
