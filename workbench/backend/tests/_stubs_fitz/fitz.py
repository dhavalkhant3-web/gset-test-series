"""TEST-ONLY PyMuPDF stand-in backed by pypdf; used only to run the untouched V1.5 app
in the before/after simulation when PyMuPDF is not installed."""
import builtins
from pypdf import PdfReader


class _Page:
    def __init__(self, p):
        self._p = p

    def get_text(self, *_a, **_k):
        return self._p.extract_text() or ""

    def get_images(self, *a, **k):
        try:
            return list(self._p.images)
        except Exception:
            return []


class _Doc:
    def __init__(self, path):
        self._fh = builtins.open(path, "rb")
        self._r = PdfReader(self._fh)

    def __iter__(self):
        return (_Page(p) for p in self._r.pages)

    def __len__(self):
        return len(self._r.pages)

    def __getitem__(self, i):
        return _Page(self._r.pages[i])

    def close(self):
        self._fh.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def open(path):  # noqa: A001
    return _Doc(path)
