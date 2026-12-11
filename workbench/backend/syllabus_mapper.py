"""
Syllabus mapping suggestions (V1.9). Never writes the official `syllabus_unit` field.

Method: IDF-weighted term overlap between the question (stem + options) and each
official syllabus unit of the same subject (unit title + description). Terms are
lower-cased, stop-words removed and lightly stemmed. A term that occurs in many
units ("cell", "function", "process") has low weight, so a question is not
mapped because of a common word. This is lexical matching with corpus weighting;
no embedding model is used (none is available offline), so it is reported as
"idf_keyword".

Status:
  PROVISIONAL  score >= MIN_SCORE, >= MIN_TERMS distinctive terms, and a clear margin over
               the runner-up unit. Still needs human confirmation; never auto-applied.
  REVIEW       some overlap but weak or ambiguous (top candidates kept in evidence).
  NO_MATCH     nothing useful.
Units must come from the official syllabus PDF (syllabus_units table). No unit is invented.
"""
from __future__ import annotations

import math
import re
from collections import Counter

MIN_SCORE = 0.30
MIN_TERMS = 2
MIN_MARGIN = 0.20  # V1.14.12: 0.10 let ~10% wrong units through (Life Sciences, 80 checked by eye)
METHOD = "idf_keyword"

_STOP = set("""a about above after again all also an and any are as at be because been before being below between both
but by can could did do does doing down during each either few for from further had has have having here how i if in into
is it its itself just least less many may might more most much must no nor not now of off on once only or other our out
over own per same shall should so some such than that the their them then there these they this those through thus to too
under until up upon very was we were what when where whether which while who whom why will with within without would you
your following correct incorrect statement statements true false given select option options answer choose among
below above code codes match list type types one two three four role following which used use using based""".split())
_TOKEN = re.compile(r"[A-Za-z][A-Za-z\-]{2,}|[\u0A80-\u0AFF]{2,}|[\u0900-\u097F]{2,}")


def _stem(w: str) -> str:
    w = w.lower().strip("-")
    for suf in ("ations", "ation", "ments", "ment", "ness", "ities", "ity", "ing", "ies", "es", "ed", "al", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def terms(text: str) -> set:
    return {_stem(t) for t in _TOKEN.findall(text or "") if t.lower() not in _STOP and len(t) > 2}


class SyllabusIndex:
    def __init__(self, units: list[dict]):
        self.units = [u for u in units if (u.get("unit_name") or "").strip()]
        self.unit_terms = [terms(f"{u.get('unit_name', '')} {u.get('description') or ''}") for u in self.units]
        df = Counter(t for ts in self.unit_terms for t in ts)
        n = max(1, len(self.units))
        self.idf = {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}

    def suggest(self, question_text: str, limit: int = 3) -> dict:
        q = terms(question_text)
        if not self.units:
            return {"status": "NO_SYLLABUS", "method": METHOD, "candidates": [],
                    "evidence": "no official syllabus units for this subject"}
        if not q:
            return {"status": "NO_MATCH", "method": METHOD, "candidates": [], "evidence": "no usable terms"}
        qw = sum(self.idf.get(t, max(self.idf.values(), default=1.0)) for t in q) or 1.0
        scored = []
        for u, ut in zip(self.units, self.unit_terms):
            hit = q & ut
            if not hit:
                continue
            w = sum(self.idf[t] for t in hit)
            # distinctive = appears in at most half of the units
            distinct = sorted(t for t in hit if self.idf[t] > math.log(2))
            scored.append({"unit_id": u.get("id"), "unit_name": u.get("unit_name"), "unit_no": u.get("unit_no"),
                           "score": round(min(1.0, w / qw * 2), 3), "terms": sorted(hit), "distinctive": distinct})
        scored.sort(key=lambda x: (-x["score"], str(x["unit_name"])))
        top = scored[:limit]
        if not top:
            return {"status": "NO_MATCH", "method": METHOD, "candidates": [], "evidence": "no shared terms"}
        best = top[0]
        margin = best["score"] - (top[1]["score"] if len(top) > 1 else 0.0)
        ok = best["score"] >= MIN_SCORE and len(best["distinctive"]) >= MIN_TERMS and margin >= MIN_MARGIN
        ev = (f"{best['unit_name']}: score {best['score']}, distinctive terms {best['distinctive']}, "
              f"margin {round(margin, 3)}")
        if not ok:
            why = []
            if best["score"] < MIN_SCORE:
                why.append(f"score < {MIN_SCORE}")
            if len(best["distinctive"]) < MIN_TERMS:
                why.append(f"fewer than {MIN_TERMS} distinctive terms")
            if margin < MIN_MARGIN:
                why.append("runner-up unit too close")
            ev += " | REVIEW: " + ", ".join(why)
        return {"status": "PROVISIONAL" if ok else "REVIEW", "method": METHOD, "candidates": top,
                "best": best, "confidence": best["score"], "evidence": ev}
