#!/usr/bin/env python3
"""Small client for the PS5 Web File Manager HTTP API (port 8888)."""

from __future__ import annotations

import json
import os
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request


BASE = os.environ.get("WFM_BASE", "http://127.0.0.1:8888").rstrip("/")


class WfmError(RuntimeError):
    pass


def _request(path: str, data: bytes | None = None, headers: dict[str, str] | None = None,
             method: str | None = None, timeout: int = 60):
    request = urllib.request.Request(BASE + path, data=data, headers=headers or {}, method=method)
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        body = error.read(2000).decode("utf-8", "replace")
        raise WfmError(f"HTTP {error.code} for {path}: {body}") from None


def _json(path: str, **kwargs) -> dict:
    with _request(path, **kwargs) as response:
        return json.load(response)


def list_dir(path: str) -> list[dict]:
    payload = _json("/api/list?" + urllib.parse.urlencode({"path": path}))
    if not payload.get("ok"):
        raise WfmError(str(payload))
    return payload.get("entries", [])


def _task(task_id: int) -> dict | None:
    for task in _json("/api/tasks").get("tasks", []):
        if task.get("id") == task_id:
            return task
    return None


def download(path: str, destination: pathlib.Path) -> None:
    """Download one regular file without the web UI's browser-only shortcuts."""
    body = urllib.parse.urlencode({"paths": path}).encode()
    prepared = _json(
        "/api/download/prepare",
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
        timeout=30,
    )
    if not prepared.get("ok"):
        raise WfmError(f"download prepare failed: {prepared}")
    task_id = prepared["task_id"]
    query = {"id": str(task_id), "path": path}
    if prepared.get("version"):
        query["v"] = prepared["version"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    with _request("/api/download?" + urllib.parse.urlencode(query), timeout=600) as response, partial.open("wb") as out:
        while chunk := response.read(1024 * 1024):
            out.write(chunk)
    partial.replace(destination)
    # Let the backend record the completed download before the next operation.
    for _ in range(100):
        task = _task(task_id)
        if task is None or task.get("state") in {"done", "failed", "canceled"}:
            break
        time.sleep(0.1)


def read_text(path: str) -> str:
    with _request("/api/text?" + urllib.parse.urlencode({"path": path}), timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def make_directory(parent: str, name: str) -> None:
    _json(
        "/api/mkdir?" + urllib.parse.urlencode({"path": parent, "name": name}),
        data=b"",
        method="POST",
        timeout=30,
    )


def upload(source: pathlib.Path, parent: str, name: str | None = None, overwrite: bool = False) -> None:
    data = source.read_bytes()
    name = name or source.name
    mtime_ms = int(source.stat().st_mtime * 1000)
    manifest = urllib.parse.urlencode({
        "path": parent,
        "src": name,
        "total": str(len(data)),
        "count": "1",
        "rels": name,
        "sizes": f"{len(data)}:{mtime_ms}",
    }).encode()
    prepared = _json(
        "/api/upload/prepare",
        data=manifest,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
        timeout=30,
    )
    if prepared.get("resume_pending"):
        raise WfmError("unexpected pending resumable upload; refusing to resume without inspection")
    task_id = prepared["task_id"]
    headers = {
        "Content-Type": "application/octet-stream",
        "X-WFM-Task-ID": str(task_id),
        "X-WFM-Index": "1",
        "X-WFM-Path": urllib.parse.quote(parent, safe=""),
        "X-WFM-Rel": urllib.parse.quote(name, safe=""),
        "X-WFM-Size": str(len(data)),
        "X-WFM-Overwrite": "1" if overwrite else "0",
        "X-WFM-Modified": str(mtime_ms),
    }
    with _request("/api/upload-file", data=data, headers=headers, method="POST", timeout=600) as response:
        json.load(response)
    for _ in range(100):
        task = _task(task_id)
        if task is None or task.get("state") in {"done", "failed", "canceled"}:
            break
        time.sleep(0.1)
    _json("/api/upload/finish?" + urllib.parse.urlencode({"task_id": str(task_id)}), data=b"", method="POST")


if __name__ == "__main__":
    import sys

    for entry in list_dir(sys.argv[1] if len(sys.argv) > 1 else "/"):
        print(("d" if entry["type"] == "d" else "f"), entry["name"], entry.get("size", 0))
