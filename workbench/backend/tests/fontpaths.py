"""Fonts for building the Hindi / Gujarati test PDFs on Linux (Noto) and Windows (Nirmala UI, Mangal, Shruti).
None when no suitable font exists - the tests that need it are then skipped, never failed."""
import os

_NOTO = "/usr/share/fonts/truetype/noto"
_WIN = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def _first(paths):
    if os.environ.get("GSET_TEST_NO_INDIC_FONTS") == "1":      # lets the skip path itself be tested
        return None
    return next((p for p in paths if os.path.isfile(p)), None)


DEVA = _first([os.path.join(_NOTO, "NotoSansDevanagari-Regular.ttf"), os.path.join(_WIN, "Nirmala.ttf"),
               os.path.join(_WIN, "mangal.ttf"), os.path.join(_WIN, "Mangal.ttf")])
GUJ = _first([os.path.join(_NOTO, "NotoSansGujarati-Regular.ttf"), os.path.join(_WIN, "Nirmala.ttf"),
              os.path.join(_WIN, "shruti.ttf"), os.path.join(_WIN, "Shruti.ttf")])


def tesseract():
    """Same lookup as the application (PATH, GSET_TESSERACT_CMD, C:\\Program Files\\Tesseract-OCR)."""
    import auto_classifier as ac
    return ac.find_tesseract() if ac.ocr_available()["available"] else None
