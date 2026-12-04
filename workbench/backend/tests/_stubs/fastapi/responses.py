class HTMLResponse(str):
    pass


class JSONResponse:
    def __init__(self, status_code=200, content=None):
        self.status_code, self.content = status_code, content


class FileResponse:
    def __init__(self, path, media_type=None, filename=None):
        self.path, self.media_type, self.filename = path, media_type, filename
