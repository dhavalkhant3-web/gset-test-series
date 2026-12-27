#!/usr/bin/env python3
"""Save the scanned official key pages where OCR and the bank disagree, for a person to read."""
import subprocess, time, urllib.request
from pathlib import Path

URLS = [
    "https://gujaratset.ac.in/assets/anskey/paperII/sept13/sept1313.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy06/jy0603.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jan02/jan0217.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/oct11/oct1123.pdf",
]
OUT = Path(__file__).resolve().parents[1] / "reports/evidence/official_keys"
OUT.mkdir(parents=True, exist_ok=True)
for url in URLS:
    name = url.rsplit("/", 1)[-1][:-4]
    pdf = Path("/tmp") / (name + ".pdf")
    for attempt in range(6):
        try:
            pdf.write_bytes(urllib.request.urlopen(url, timeout=120).read())
            break
        except OSError as exc:
            print("retry", name, exc)
            time.sleep(8 * (attempt + 1))
    else:
        print("FAILED", name)
        continue
    subprocess.run(["pdftoppm", "-r", "90", "-gray", "-jpeg", "-jpegopt", "quality=60", str(pdf), str(OUT / name)], check=True)
print("CROPPED", len(list(OUT.glob("*.jpg"))), "pages")

# Printed questions whose stored wording needed a second look.
import crop_official_figures as crop
crop.OUT = OUT.parent / "questions"
crop.OUT.mkdir(parents=True, exist_ok=True)
crop.FIGURES = {
    "iks_nov25_q78": ("nov25", "29", 78, None),
    "english_dec08_q3": ("dec08", "12", 3, None),
    "english_jy06_q50": ("jy06", "12", 50, None),
    "english_jy04_q26": ("jy04", "12", 26, None),
    "library_jy06_q20": ("jy06", "15", 20, None),
}
crop.main()
