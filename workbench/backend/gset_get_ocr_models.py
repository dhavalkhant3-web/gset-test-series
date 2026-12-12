"""V1.14.20: download the more accurate Tesseract "best" models once (free, from the Tesseract project on GitHub)
into the folder tessdata_best next to this file. The workbench then reads the Gujarati / Hindi / Sanskrit column
of two-language pages with them. Without them everything still works with the standard models.

usage: python gset_get_ocr_models.py            (AUTO_GSET.bat calls it by itself; nothing happens if done)
"""
from __future__ import annotations

import os
import shutil
import sys
import urllib.request

import ocr_engine

URL = "https://github.com/tesseract-ocr/tessdata_best/raw/main/{}.traineddata"
LANGS = ("eng", "guj", "hin", "san")


def _std_tessdata() -> str | None:
    try:
        import auto_classifier
        cmd = auto_classifier.find_tesseract()
    except Exception:
        cmd = shutil.which("tesseract")
    for d in filter(None, [os.environ.get("TESSDATA_PREFIX"),
                           os.path.join(os.path.dirname(cmd), "tessdata") if cmd else None,
                           "/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tesseract-ocr/4.00/tessdata"]):
        if os.path.isfile(os.path.join(d, "configs", "tsv")):
            return d
    return None


def ensure(quiet: bool = False) -> bool:
    dest = ocr_engine.BEST_DIR
    os.makedirs(dest, exist_ok=True)
    ok = True
    if not os.path.isfile(os.path.join(dest, "configs", "tsv")):
        std = _std_tessdata()
        if std:
            shutil.copytree(os.path.join(std, "configs"), os.path.join(dest, "configs"), dirs_exist_ok=True)
        else:
            ok = False
            print("  OCR models: Tesseract 'configs' folder not found; standard models stay in use")
    for lang in LANGS:
        f = os.path.join(dest, f"{lang}.traineddata")
        if os.path.isfile(f) and os.path.getsize(f) > 1_000_000:
            continue
        try:
            if not quiet:
                print(f"  downloading better OCR model: {lang} ...")
            tmp = f + ".part"
            urllib.request.urlretrieve(URL.format(lang), tmp)
            if os.path.getsize(tmp) < 1_000_000:
                raise OSError("file too small")
            os.replace(tmp, f)
        except Exception as e:          # offline: the standard models are used
            ok = False
            print(f"  OCR model {lang} not downloaded ({type(e).__name__}); standard model stays in use")
    return ok


if __name__ == "__main__":
    sys.exit(0 if ensure() else 1)
