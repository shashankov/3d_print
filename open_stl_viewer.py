"""Zero-dependency local HTTP server for stl_viewer.html.

Serves the 3d_print workspace over http://127.0.0.1 so stl_viewer.html can:
- Auto-detect and open the most recently modified STL in the workspace.
- List all workspace STLs sorted newest-first with one-click switching/refresh.
- Use the browser's File System Access API (secure context) reliably.
"""

from __future__ import annotations

import http.server
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

APP_ID = "stl_viewer_3d_print"
ROOT_DIR = Path(__file__).resolve().parent
VIEWER_FILE = ROOT_DIR / "stl_viewer.html"
PREFERRED_PORT = 18765
SKIP_DIRS = {".venv", ".agents", ".git", "__pycache__", "node_modules"}


def is_backup_path(rel_path: Path) -> bool:
    return any(part.lower().startswith("saved_") for part in rel_path.parts[:-1])


def scan_stl_models() -> list[dict]:
    models: list[dict] = []
    for dirpath, dirnames, filenames in os.walk(ROOT_DIR):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")
        )
        for fname in filenames:
            if not fname.lower().endswith(".stl"):
                continue
            full = Path(dirpath) / fname
            try:
                stat = full.stat()
            except OSError:
                continue
            rel = full.relative_to(ROOT_DIR)
            folder = rel.parent.as_posix()
            models.append(
                {
                    "path": rel.as_posix(),
                    "name": rel.name,
                    "folder": "" if folder == "." else folder,
                    "mtime": int(stat.st_mtime * 1000),
                    "size": stat.st_size,
                    "is_backup": is_backup_path(rel),
                }
            )
    models.sort(key=lambda m: (m["is_backup"], -m["mtime"], m["path"].lower()))
    return models


def resolve_stl_path(rel_str: str) -> Path | None:
    if not rel_str:
        return None
    rel_clean = rel_str.replace("\\", "/").lstrip("/")
    candidate = (ROOT_DIR / rel_clean).resolve()
    try:
        candidate.relative_to(ROOT_DIR)
    except ValueError:
        return None
    if candidate.suffix.lower() != ".stl" or not candidate.is_file():
        return None
    return candidate


def check_existing_server(port: int) -> bool:
    url = f"http://127.0.0.1:{port}/api/ping"
    try:
        with urllib.request.urlopen(url, timeout=0.6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return (
                data.get("app") == APP_ID
                and Path(data.get("root", "")).resolve() == ROOT_DIR
            )
    except (OSError, ValueError, urllib.error.URLError):
        return False


class ViewerHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Keep console output quiet and readable
        pass

    def _send_bytes(
        self,
        body: bytes,
        content_type: str,
        status: int = 200,
        no_store: bool = True,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if no_store:
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status=status)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html", "/stl_viewer.html"):
            if not VIEWER_FILE.is_file():
                self._send_bytes(
                    b"stl_viewer.html not found",
                    "text/plain; charset=utf-8",
                    status=404,
                )
                return
            self._send_bytes(
                VIEWER_FILE.read_bytes(), "text/html; charset=utf-8", status=200
            )
            return

        if path == "/api/ping":
            self._send_json({"app": APP_ID, "root": str(ROOT_DIR), "ok": True})
            return

        if path == "/api/models":
            models = scan_stl_models()
            self._send_json(
                {
                    "rootName": ROOT_DIR.name,
                    "models": models,
                }
            )
            return

        if path == "/api/stl":
            qs = urllib.parse.parse_qs(parsed.query)
            rel_values = qs.get("path", [])
            if not rel_values:
                self._send_json({"error": "Missing path parameter"}, status=400)
                return
            stl_path = resolve_stl_path(rel_values[0])
            if stl_path is None:
                self._send_json({"error": "STL file not found"}, status=404)
                return
            try:
                data = stl_path.read_bytes()
            except OSError as exc:
                self._send_json({"error": str(exc)}, status=500)
                return
            self._send_bytes(data, "model/stl", status=200, no_store=True)
            return

        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        self._send_bytes(b"Not found", "text/plain; charset=utf-8", status=404)


def make_server() -> tuple[http.server.ThreadingHTTPServer, int]:
    for port in (PREFERRED_PORT, 0):
        try:
            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), ViewerHandler)
            return httpd, httpd.server_address[1]
        except OSError:
            if port == 0:
                raise
    raise RuntimeError("Could not bind a local port")


def build_url(port: int, target_arg: str | None) -> str:
    base = f"http://127.0.0.1:{port}/"
    if not target_arg:
        return base
    target = Path(target_arg)
    if not target.is_absolute():
        target = (Path.cwd() / target).resolve()
    else:
        target = target.resolve()
    try:
        rel = target.relative_to(ROOT_DIR)
        if rel.suffix.lower() == ".stl" and target.is_file():
            return f"{base}?file={urllib.parse.quote(rel.as_posix())}"
    except ValueError:
        pass
    return base


def main() -> int:
    target_arg = sys.argv[1] if len(sys.argv) > 1 else None

    if check_existing_server(PREFERRED_PORT):
        url = build_url(PREFERRED_PORT, target_arg)
        print(f"STL Viewer server already running at {url}")
        webbrowser.open(url)
        return 0

    httpd, port = make_server()
    url = build_url(port, target_arg)
    print(f"Serving {ROOT_DIR}")
    print(f"STL Viewer: {url}")
    print("Close this window (or press Ctrl+C) to stop the local server.")
    webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
