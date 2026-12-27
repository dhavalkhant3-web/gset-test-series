"""One place that turns the stored syllabus status texts into five states."""


def mapping(q):
    s = str(q.get("syllabus_mapping_status") or q.get("unit_mapping_status") or "").lower()
    if not s or "pending" in s and "provisional" not in s or "unmapped" in s or "manual_review_required" in s:
        return "pending"
    if "awaiting_subject_expert" in s:
        return "content_reviewed"
    if "provis" in s or "closest" in s:
        return "provisional"
    if "outside" in s or "not_in_" in s or "out_of" in s:
        return "outside"
    return "confirmed"
