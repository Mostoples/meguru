"""Server lokal untuk uji coba (MIME type .js benar di Windows). Jalankan: python tools/serve.py"""
import http.server
import functools
from pathlib import Path

PUBLIC = Path(__file__).resolve().parents[1] / "public"


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
                      ".webmanifest": "application/manifest+json", ".svg": "image/svg+xml", ".dxf": "application/dxf",
                      ".glb": "model/gltf-binary", ".webp": "image/webp", ".webm": "video/webm", ".mp4": "video/mp4"}


if __name__ == "__main__":
    port = 5173
    print(f"MEGURU di http://localhost:{port}")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(PUBLIC))).serve_forever()
