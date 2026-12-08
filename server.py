#!/usr/bin/env python3
"""Authenticated Native Standalone HTTP & Cloud-FS Server for Audicee (`as.broacee.my.id`)."""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import http.cookies
import json
import mimetypes
import os
import posixpath
import re
import secrets
import threading
import time
import urllib.parse
import zipfile
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import bcrypt as _bcrypt
except Exception:
    _bcrypt = None

ROOT_DIR = Path(__file__).resolve().parent
SESSIONS_DIR = ROOT_DIR / "sessions"
CLOUD_HOME_DIR = ROOT_DIR / "cloud-home"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
(CLOUD_HOME_DIR / "AudioStudio").mkdir(parents=True, exist_ok=True)

PUBLIC_ORIGIN = os.environ.get("AS_PUBLIC_ORIGIN", "https://as.broacee.my.id").rstrip("/")
HOMEPAGE_CADDYFILE = Path("/root/.hermes/apps/homepage/proxy/Caddyfile")
SECRET_FILE = ROOT_DIR / ".auth_secret"

if SECRET_FILE.is_file():
    AUTH_SECRET = SECRET_FILE.read_bytes().strip()
else:
    AUTH_SECRET = secrets.token_bytes(32)
    SECRET_FILE.write_bytes(AUTH_SECRET)
    os.chmod(SECRET_FILE, 0o600)

COOKIE_NAME = "as_cloud_session"
SESSION_TTL_SEC = 7 * 24 * 3600

_AUTH_LOCK = threading.Lock()
_AUTH_CACHE: dict = {"mtime": None, "users": {}}
_FAIL_TRACKER: dict[str, list[float]] = {}
_BASIC_AUTH_LINE_RE = re.compile(r"^\s*([A-Za-z0-9._-]+)\s+(\$2[aby]\$\d+\$[./A-Za-z0-9]{53})\s*$")

VIRTUAL_MOUNTS: dict[str, Path] = {
    "gdrive": Path("/mnt/gdrive"),
    "bfm": Path("/root/.hermes/bfm"),
    "audio-studio": Path("/root/.hermes/audio-studio"),
    "sessions": SESSIONS_DIR,
    "admin": CLOUD_HOME_DIR,
}
if Path("/mnt/storage").exists():
    VIRTUAL_MOUNTS["storage"] = Path("/mnt/storage")

mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("application/json", ".json")
mimetypes.add_type("application/json", ".asesx")
mimetypes.add_type("application/zip", ".zip")
mimetypes.add_type("audio/wav", ".wav")
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("audio/flac", ".flac")
mimetypes.add_type("audio/ogg", ".ogg")


def _load_caddy_users() -> dict[str, str]:
    try:
        st = HOMEPAGE_CADDYFILE.stat()
        mtime = st.st_mtime_ns
    except OSError:
        return {}
    with _AUTH_LOCK:
        if _AUTH_CACHE["mtime"] == mtime:
            return _AUTH_CACHE["users"]
        users: dict[str, str] = {}
        in_block = False
        for line in HOMEPAGE_CADDYFILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("basic_auth") and "{" in s:
                in_block = True
                continue
            if in_block:
                if s.startswith("}"):
                    in_block = False
                    continue
                m = _BASIC_AUTH_LINE_RE.match(line)
                if m:
                    users[m.group(1)] = m.group(2)
        _AUTH_CACHE["mtime"] = mtime
        _AUTH_CACHE["users"] = users
        return users


def _check_password(username: str, password: str) -> bool:
    users = _load_caddy_users()
    hashed = users.get(username)
    if not hashed or _bcrypt is None:
        return False
    try:
        return bool(_bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8")))
    except Exception:
        return False


def _sign_token(username: str) -> str:
    exp = int(time.time()) + SESSION_TTL_SEC
    payload = f"{username}:{exp}".encode("utf-8")
    sig = hmac.new(AUTH_SECRET, payload, hashlib.sha256).hexdigest()
    raw = f"{username}:{exp}:{sig}".encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _verify_token(token: str) -> str | None:
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8")
        username, exp_s, sig = raw.split(":", 2)
        if int(exp_s) < int(time.time()):
            return None
        expected = hmac.new(AUTH_SECRET, f"{username}:{exp_s}".encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        if username not in _load_caddy_users():
            return None
        return username
    except Exception:
        return None


def _normalize_vpath(raw_path: str) -> str:
    p = (raw_path or "/").strip()
    if p == "~" or p.startswith("~/"):
        p = "/admin" + p[1:]
    if not p.startswith("/"):
        p = "/" + p
    norm = posixpath.normpath(p)
    if not norm.startswith("/"):
        norm = "/" + norm
    return norm


def _resolve_vpath(raw_path: str) -> tuple[str, Path | None]:
    """Return (normalized_vpath, real_host_path_or_None_if_virtual_root)."""
    norm = _normalize_vpath(raw_path)
    if norm == "/":
        return "/", None
    parts = [x for x in norm.split("/") if x]
    top = parts[0]
    if top not in VIRTUAL_MOUNTS:
        raise FileNotFoundError(f"Folder tidak ditemukan: {norm}")
    base = VIRTUAL_MOUNTS[top].resolve()
    rel = "/".join(parts[1:])
    cand = (base / rel).resolve() if rel else base
    if cand != base and base not in cand.parents:
        raise PermissionError(f"Akses ditolak di luar root: {norm}")
    return norm, cand


def _stat_entry(vpath: str, host_path: Path) -> dict:
    st = host_path.stat()
    is_dir = host_path.is_dir()
    name = posixpath.basename(vpath.rstrip("/")) or "/"
    return {
        "name": name,
        "path": vpath,
        "is_dir": is_dir,
        "isDir": is_dir,
        "size": 0 if is_dir else st.st_size,
        "modified": int(st.st_mtime * 1000),
    }


def _safe_session_file(filename: str) -> Path | None:
    clean = os.path.basename(filename)
    if not clean or clean != filename or not re.fullmatch(r"[A-Za-z0-9._-]+", clean):
        return None
    cand = (SESSIONS_DIR / clean).resolve()
    if SESSIONS_DIR.resolve() not in cand.parents:
        return None
    return cand


def _list_sessions() -> list[dict]:
    items = []
    for zf in sorted(SESSIONS_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True):
        stem = zf.stem
        meta_file = SESSIONS_DIR / f"{stem}.meta.json"
        meta = {}
        if meta_file.is_file():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        st = zf.stat()
        qs = urllib.parse.urlencode({"session": stem})
        items.append({
            "name": stem,
            "zip_file": zf.name,
            "size_bytes": st.st_size,
            "updated_at": int(st.st_mtime),
            "tracks": meta.get("tracks"),
            "clips": meta.get("clips"),
            "duration_s": meta.get("total_duration_s"),
            "url": f"{PUBLIC_ORIGIN}/?{qs}",
        })
    return items


class StandaloneHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def _current_user(self) -> str | None:
        raw_cookie = self.headers.get("Cookie")
        if not raw_cookie:
            return None
        c = http.cookies.SimpleCookie()
        try:
            c.load(raw_cookie)
        except Exception:
            return None
        morsel = c.get(COOKIE_NAME)
        if not morsel:
            return None
        return _verify_token(morsel.value)

    def _require_auth(self) -> str | None:
        user = self._current_user()
        if not user:
            self._send_json({"ok": False, "error": "Unauthorized — silakan Sign In terlebih dahulu."}, status=401)
            return None
        return user

    def _client_ip(self) -> str:
        fwd = self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For")
        if fwd:
            return fwd.split(",")[0].strip()
        return self.client_address[0]

    def _send_json(self, obj: dict, status: int = 200, extra_headers: dict[str, str] | None = None) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json({"ok": True, "mode": "standalone-auth", "signed_in": bool(self._current_user())})
            return

        if path == "/api/auth/me":
            user = self._current_user()
            self._send_json({"ok": True, "signedIn": bool(user), "username": user})
            return

        # Protected session APIs
        if path == "/api/sessions":
            if not self._require_auth():
                return
            self._send_json({"ok": True, "sessions": _list_sessions()})
            return

        if path.startswith("/api/sessions/"):
            if not self._require_auth():
                return
            fname = urllib.parse.unquote(path[len("/api/sessions/") :])
            target = _safe_session_file(fname)
            if not target or not target.is_file():
                self._send_json({"ok": False, "error": "Session file not found"}, status=404)
                return
            data = target.read_bytes()
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", f'inline; filename="{target.name}"')
            self.end_headers()
            self.wfile.write(data)
            return

        # Protected Cloud FS APIs
        if path == "/api/fs/readdir":
            if not self._require_auth():
                return
            raw_p = (qs.get("path") or ["/"])[0]
            try:
                norm, host_p = _resolve_vpath(raw_p)
                if host_p is None:
                    entries = []
                    for mount_name, mount_target in VIRTUAL_MOUNTS.items():
                        if mount_target.exists():
                            entries.append(_stat_entry(f"/{mount_name}", mount_target))
                    self._send_json({"ok": True, "path": "/", "items": entries})
                    return
                if not host_p.exists():
                    self._send_json({"ok": False, "code": "subject_does_not_exist", "error": "Not found"}, status=404)
                    return
                if not host_p.is_dir():
                    self._send_json({"ok": False, "error": "Not a directory"}, status=400)
                    return
                items = []
                for child in sorted(host_p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                    if child.name.startswith("."):
                        continue
                    try:
                        child_vp = f"{norm.rstrip('/')}/{child.name}"
                        items.append(_stat_entry(child_vp, child))
                    except OSError:
                        continue
                self._send_json({"ok": True, "path": norm, "items": items})
            except PermissionError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=403)
            except FileNotFoundError as exc:
                self._send_json({"ok": False, "code": "subject_does_not_exist", "error": str(exc)}, status=404)
            return

        if path == "/api/fs/stat":
            if not self._require_auth():
                return
            raw_p = (qs.get("path") or ["/"])[0]
            try:
                norm, host_p = _resolve_vpath(raw_p)
                if host_p is None:
                    self._send_json({"ok": True, "item": {"name": "/", "path": "/", "is_dir": True, "isDir": True, "size": 0}})
                    return
                if not host_p.exists():
                    self._send_json({"ok": False, "code": "subject_does_not_exist", "error": "Not found"}, status=404)
                    return
                self._send_json({"ok": True, "item": _stat_entry(norm, host_p)})
            except PermissionError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=403)
            except FileNotFoundError as exc:
                self._send_json({"ok": False, "code": "subject_does_not_exist", "error": str(exc)}, status=404)
            return

        if path == "/api/fs/read":
            if not self._require_auth():
                return
            raw_p = (qs.get("path") or [""])[0]
            try:
                norm, host_p = _resolve_vpath(raw_p)
                if host_p is None or not host_p.is_file():
                    self._send_json({"ok": False, "code": "subject_does_not_exist", "error": "File not found"}, status=404)
                    return
                file_size = host_p.stat().st_size
                ctype = mimetypes.guess_type(host_p.name)[0] or "application/octet-stream"

                offset_q = qs.get("offset")
                count_q = qs.get("byte_count")
                range_hdr = self.headers.get("Range")

                if offset_q is not None or count_q is not None:
                    off = max(0, int((offset_q or ["0"])[0]))
                    cnt = int(count_q[0]) if count_q is not None else max(0, file_size - off)
                    with host_p.open("rb") as fh:
                        fh.seek(off)
                        chunk = fh.read(max(0, cnt))
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(chunk)))
                    self.end_headers()
                    self.wfile.write(chunk)
                    return

                if range_hdr and range_hdr.startswith("bytes="):
                    spec = range_hdr[6:].split(",")[0].strip()
                    a_s, _, b_s = spec.partition("-")
                    start = int(a_s) if a_s else 0
                    end = int(b_s) if b_s else file_size - 1
                    end = min(end, file_size - 1)
                    if start > end or start >= file_size:
                        self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                        self.send_header("Content-Range", f"bytes */{file_size}")
                        self.end_headers()
                        return
                    length = end - start + 1
                    with host_p.open("rb") as fh:
                        fh.seek(start)
                        chunk = fh.read(length)
                    self.send_response(HTTPStatus.PARTIAL_CONTENT)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                    self.send_header("Content-Length", str(len(chunk)))
                    self.end_headers()
                    self.wfile.write(chunk)
                    return

                data = host_p.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except PermissionError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=403)
            except FileNotFoundError as exc:
                self._send_json({"ok": False, "code": "subject_does_not_exist", "error": str(exc)}, status=404)
            return

        rel = path.lstrip("/")
        if rel and "." not in os.path.basename(rel) and not (ROOT_DIR / rel).exists():
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/auth/login":
            ip = self._client_ip()
            now = time.time()
            with _AUTH_LOCK:
                recent = [t for t in _FAIL_TRACKER.get(ip, []) if now - t < 300]
                _FAIL_TRACKER[ip] = recent
                if len(recent) >= 8:
                    self._send_json({"ok": False, "error": "Terlalu banyak percobaan login. Coba lagi 5 menit."}, status=429)
                    return
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 8192:
                self._send_json({"ok": False, "error": "Invalid login payload"}, status=400)
                return
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception:
                self._send_json({"ok": False, "error": "Invalid JSON"}, status=400)
                return
            username = str(body.get("username") or "").strip()
            password = str(body.get("password") or "")
            if not _check_password(username, password):
                with _AUTH_LOCK:
                    _FAIL_TRACKER.setdefault(ip, []).append(now)
                self._send_json({"ok": False, "error": "Username atau password salah."}, status=401)
                return
            with _AUTH_LOCK:
                _FAIL_TRACKER.pop(ip, None)
            tok = _sign_token(username)
            cookie_val = f"{COOKIE_NAME}={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age={SESSION_TTL_SEC}"
            if self.headers.get("X-Forwarded-Proto") == "https" or PUBLIC_ORIGIN.startswith("https://"):
                cookie_val += "; Secure"
            self._send_json({"ok": True, "signedIn": True, "username": username}, extra_headers={"Set-Cookie": cookie_val})
            return

        if path == "/api/auth/logout":
            cookie_val = f"{COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
            self._send_json({"ok": True, "signedIn": False}, extra_headers={"Set-Cookie": cookie_val})
            return

        if path == "/api/fs/write":
            if not self._require_auth():
                return
            raw_p = (qs.get("path") or [""])[0]
            overwrite = (qs.get("overwrite") or ["1"])[0] not in ("0", "false", "False")
            create_parents = (qs.get("createMissingParents") or ["1"])[0] not in ("0", "false", "False")
            length = int(self.headers.get("Content-Length") or "0")
            if length < 0 or length > 600 * 1024 * 1024:
                self._send_json({"ok": False, "error": "Ukuran file tidak valid"}, status=400)
                return
            try:
                norm, host_p = _resolve_vpath(raw_p)
                if host_p is None:
                    self._send_json({"ok": False, "error": "Tidak bisa menulis ke root /"}, status=400)
                    return
                if host_p.exists() and not overwrite:
                    self._send_json({"ok": False, "error": "File sudah ada"}, status=409)
                    return
                if create_parents:
                    host_p.parent.mkdir(parents=True, exist_ok=True)
                elif not host_p.parent.is_dir():
                    self._send_json({"ok": False, "error": "Folder tujuan tidak ditemukan"}, status=404)
                    return

                remaining = length
                with host_p.open("wb") as fh:
                    while remaining > 0:
                        chunk = self.rfile.read(min(1024 * 1024, remaining))
                        if not chunk:
                            break
                        fh.write(chunk)
                        remaining -= len(chunk)

                # If an .asesx file was saved into /sessions or /admin/AudioStudio, auto-bundle zip for VPS Sessions list
                if host_p.suffix.lower() == ".asesx" and (
                    SESSIONS_DIR.resolve() in host_p.parents or CLOUD_HOME_DIR.resolve() in host_p.parents
                ):
                    self._sync_asesx_zip(host_p)

                self._send_json({"ok": True, "item": _stat_entry(norm, host_p)})
            except PermissionError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=403)
            except FileNotFoundError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=404)
            return

        if path == "/api/sessions/upload":
            if not self._require_auth():
                return
            raw_name = (qs.get("name") or ["uploaded-session"])[0]
            slug = re.sub(r"\.zip$", "", raw_name.strip(), flags=re.I)
            slug = re.sub(r"[^A-Za-z0-9._-]+", "-", slug).strip("-._") or "uploaded-session"
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 500 * 1024 * 1024:
                self._send_json({"ok": False, "error": "Invalid payload size"}, status=400)
                return

            body = self.rfile.read(length)
            target_zip = SESSIONS_DIR / f"{slug}.zip"
            target_zip.write_bytes(body)

            meta: dict = {"session_name": slug, "zip_path": str(target_zip)}
            try:
                with zipfile.ZipFile(target_zip, "r") as zf:
                    asesx_names = [n for n in zf.namelist() if n.lower().endswith(".asesx") and "/" not in n]
                    if asesx_names:
                        doc = json.loads(zf.read(asesx_names[0]).decode("utf-8"))
                        sess = doc.get("session") or {}
                        sr = int(sess.get("sampleRate") or 48000)
                        clips = sess.get("clips") or []
                        max_end = max([int(c.get("start", 0)) + int(c.get("length", 0)) for c in clips] or [0])
                        meta["tracks"] = len(sess.get("tracks") or [])
                        meta["clips"] = len(clips)
                        meta["total_duration_s"] = round(max_end / sr, 3)
            except Exception:
                pass

            (SESSIONS_DIR / f"{slug}.meta.json").write_text(
                json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            qs_out = urllib.parse.urlencode({"session": slug})
            self._send_json({"ok": True, "name": slug, "url": f"{PUBLIC_ORIGIN}/?{qs_out}", **meta})
            return

        self._send_json({"ok": False, "error": "Not found"}, status=404)

    def _sync_asesx_zip(self, asesx_path: Path) -> None:
        try:
            doc = json.loads(asesx_path.read_text(encoding="utf-8"))
            sess = doc.get("session") or {}
            sr = int(sess.get("sampleRate") or 48000)
            clips = sess.get("clips") or []
            max_end = max([int(c.get("start", 0)) + int(c.get("length", 0)) for c in clips] or [0])
            slug = re.sub(r"[^A-Za-z0-9._-]+", "-", asesx_path.stem).strip("-._") or "session"
            zip_out = SESSIONS_DIR / f"{slug}.zip"
            with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.write(asesx_path, arcname=asesx_path.name)
                for src in doc.get("sources") or []:
                    rel_f = src.get("file")
                    if not rel_f:
                        continue
                    media_file = (asesx_path.parent / rel_f).resolve()
                    if media_file.is_file():
                        zf.write(media_file, arcname=rel_f)
            meta = {
                "session_name": slug,
                "asesx_file": asesx_path.name,
                "zip_path": str(zip_out),
                "tracks": len(sess.get("tracks") or []),
                "clips": len(clips),
                "sources": len(doc.get("sources") or []),
                "total_duration_s": round(max_end / sr, 3),
            }
            (SESSIONS_DIR / f"{slug}.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        except Exception:
            pass

    def log_message(self, fmt: str, *args) -> None:
        print(f"[as-standalone] {self.address_string()} - {fmt % args}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone Audicee Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8791)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), StandaloneHandler)
    print(f"[as-standalone] Serving {ROOT_DIR} on http://{args.host}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
