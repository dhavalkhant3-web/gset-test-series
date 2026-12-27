#!/usr/bin/env python3
"""Save the scanned official key pages where OCR and the bank disagree, for a person to read."""
import subprocess, time, urllib.request
from pathlib import Path

URLS = [
    "https://gujaratset.ac.in/assets/anskey/paperII/dec02/dec0202.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/dec03/dec0301.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jan02/jan0208.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy04/jy0409.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy06/jy0601.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy06/jy0605.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy06/jy0609.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy06/jy0611.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/jy06/jy0623.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/oct11/oct1105.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/oct11/oct1111.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/sept13/sept1304.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/sept13/sept1305.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/sept13/sept1311.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/sept13/sept1316.pdf",
    "https://gujaratset.ac.in/assets/anskey/paperII/sept13/sept1317.pdf"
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
