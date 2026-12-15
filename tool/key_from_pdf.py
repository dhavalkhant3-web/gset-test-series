"""Write answer_keys/<tag>_paper2.json from an official text-layer final answer key PDF.
Usage: python3 tool/key_from_pdf.py <tag> <key.pdf> "<Exam name>"
"""
import json, re, subprocess, sys
from pathlib import Path

tag, pdf, exam = sys.argv[1], sys.argv[2], sys.argv[3]
text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
assert "Math" in text, "not a Mathematical Sciences key"
ans = {int(n): a for n, a in re.findall(r"(\d+)\s+([ABCDZX])\b", text)}
total = max(ans)
assert sorted(ans) == list(range(1, total + 1)), "key incomplete"
out = {
    "subject": "Mathematical Sciences", "subject_code": "01", "exam": exam, "paper": "Paper-II",
    "source_file": re.sub(r" \(\d+\)", "", Path(pdf).name),
    "source_type": "official GSET final answer key (text PDF)",
    "source_verified": True,
    "verification_note": "Read directly from the official GSET final answer key PDF. Questions marked Z are not considered for evaluation.",
    "answers": {str(n): ans[n] for n in range(1, total + 1)},
}
dest = Path(__file__).resolve().parents[1] / f"assets/subjects/mathematical_sciences/answer_keys/{tag}_paper2.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(dest.name, total, "Z/X:", [n for n in ans if ans[n] in "ZX"])
