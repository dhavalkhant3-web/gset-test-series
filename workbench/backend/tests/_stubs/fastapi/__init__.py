"""TEST-ONLY stand-in for FastAPI, used only when the real package is not installed.
Decorators return the original function so route handlers can be called directly.
It does NOT emulate HTTP, validation or dependency injection."""
__GSET_TEST_STUB__ = True


class HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        super().__init__(detail)
        self.status_code, self.detail = status_code, detail


class UploadFile:
    def __init__(self, filename=None, file=None):
        self.filename, self.file = filename, file


class Request:
    pass


def File(default=None, *a, **k):
    return default


def Form(default=None, *a, **k):
    return default


class FastAPI:
    def __init__(self, *a, **k):
        self.routes = []

    def _reg(self, method, path):
        def deco(fn):
            self.routes.append((method, path, fn.__name__))
            return fn
        return deco

    def get(self, path, **k): return self._reg("GET", path)
    def post(self, path, **k): return self._reg("POST", path)
    def patch(self, path, **k): return self._reg("PATCH", path)
    def put(self, path, **k): return self._reg("PUT", path)
    def delete(self, path, **k): return self._reg("DELETE", path)

    def exception_handler(self, exc):
        def deco(fn):
            return fn
        return deco

    def mount(self, *a, **k):
        pass
