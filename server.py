import http.server
import io
import json
from pypdf import PdfWriter

PORT = 8083

def merge_pdfs(files_list):
    writer = PdfWriter()
    for item in files_list:
        data = item.get("data", b"")
        if data:
            writer.append(io.BytesIO(data))
    out = io.BytesIO()
    writer.write(out)
    writer.close()
    return out.getvalue()

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory="public", **kwargs)
    def do_POST(self):
        if self.path == "/api/merge":
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            # Multipart parser for multiple PDF fields named "files"
            ctype = self.headers.get("Content-Type", "")
            boundary = None
            for part in ctype.split(";"):
                part = part.strip()
                if part.startswith("boundary="):
                    boundary = part.split("=", 1)[1].strip("\"")
            parts = []
            if boundary:
                delim = ("--" + boundary).encode()
                for chunk in raw.split(delim)[1:-1]:
                    if b"\r\n\r\n" in chunk:
                        _, body = chunk.split(b"\r\n\r\n", 1)
                        body = body.removesuffix(b"\r\n")
                        parts.append({"data": body})
            merged = merge_pdfs(parts)
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", "attachment; filename=\"merged.pdf\"")
            self.send_header("Content-Length", str(len(merged)))
            self.end_headers()
            self.wfile.write(merged)
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == "__main__":
    print(f"Open http://localhost:{PORT}")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
