#!/usr/bin/env python3
"""Download and SHA-256 verify selected assets from the PS5 tools' GitHub releases."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ps5-payloads"
MANIFEST = OUT / "manifest.json"
USER_AGENT = "ps5-setup-inspector"

# (folder, GitHub repo, asset selection description / exact names or prefixes)
REPOS = [
    ("y2jb", "itsPLK/ps5-y2jb-autoloader", ["download0.dat", "y2jb_update.zip"]),
    (
        "webkit",
        "itsPLK/ps5-webkit-autoloader",
        ["webkit-autoloader-installer_v0.9.0.elf", "webkit-autoloader-host_v0.9.0.py"],
    ),
    ("kstuff-ng", "EchoStretch/kstuff-ng", ["kstuff.elf", "kstuff.elf.sha256"]),
    ("kraken-mount", "quer3q/kraken-mount", ["kraken-mount.elf", "SHA256SUMS", "payloads.json"]),
    ("ps4mount", "gasb07/ps4mount", ["ps4mount.elf", "ps4mount.elf.sha256"]),
    ("syslang", "owendswang/ps5-syslang", None),  # all language ELFs
    (
        "ps5upload",
        "phantomptr/ps5upload",
        [
            "ps5upload-13.1.44.elf",
            "PS5Upload-13.1.44-mac-arm64.dmg",
        ],
    ),
    (
        "web-file-manager",
        "owendswang/ps5-web-file-manager",
        ["web-file-mgr-v1.17.elf", "wfm-7zip-helper.elf"],
    ),
    ("yt-blocker", "Epinorr/y2jb-update-blocker", ["YT-Blocker_v1.0.2.elf"]),
]


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def choose_assets(repo: str, names: list[str] | None, assets: list[dict]) -> list[dict]:
    if names is None:
        return assets
    by_name = {asset["name"]: asset for asset in assets}
    missing = [name for name in names if name not in by_name]
    if missing:
        raise RuntimeError(f"{repo}: missing release asset(s): {missing}")
    return [by_name[name] for name in names]


def download(asset: dict, dest: Path, expected: str | None) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected:
        digest = _sha256_file(dest)
        if digest == expected:
            print(f"already verified {dest.relative_to(ROOT)}", flush=True)
            return {"path": str(dest.relative_to(ROOT)), "sha256": digest, "size": dest.stat().st_size}

    part = dest.with_suffix(dest.suffix + ".part")
    url = asset["browser_download_url"]
    print(f"downloading {dest.relative_to(ROOT)} ({asset['size']:,} bytes) ...", flush=True)
    last_error: Exception | None = None
    for attempt in range(1, 7):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as response, part.open("wb") as output:
                total = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    total += len(chunk)
            if total != asset["size"]:
                raise RuntimeError(f"short download: got {total}, expected {asset['size']}")
            actual = _sha256_file(part)
            if expected and actual != expected:
                raise RuntimeError(f"SHA-256 mismatch: got {actual}, expected {expected}")
            os.replace(part, dest)
            print(f"verified {dest.relative_to(ROOT)} sha256={actual}", flush=True)
            return {"path": str(dest.relative_to(ROOT)), "sha256": actual, "size": total}
        except Exception as error:  # noqa: BLE001 - retry with visible diagnostics
            last_error = error
            print(f"attempt {attempt} failed for {dest.name}: {error}", file=sys.stderr, flush=True)
            part.unlink(missing_ok=True)
            time.sleep(min(2 * attempt, 10))
    raise RuntimeError(f"failed to download {url}: {last_error}")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    releases: list[dict] = []
    jobs: list[tuple[str, dict, str | None]] = []

    for folder, repo, names in REPOS:
        metadata = get_json(f"https://api.github.com/repos/{repo}/releases/latest")
        assets = choose_assets(repo, names, metadata.get("assets", []))
        print(f"{repo}: {metadata.get('tag_name')} ({len(assets)} selected assets)", flush=True)
        releases.append(
            {
                "folder": folder,
                "repo": repo,
                "tag": metadata.get("tag_name"),
                "name": metadata.get("name"),
                "published_at": metadata.get("published_at"),
                "url": metadata.get("html_url"),
                "assets": [],
            }
        )
        for asset in assets:
            digest = asset.get("digest")
            expected = digest.removeprefix("sha256:") if isinstance(digest, str) and digest.startswith("sha256:") else None
            jobs.append((folder, asset, expected))

    records: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(download, asset, OUT / folder / asset["name"], expected): (folder, asset, expected)
            for folder, asset, expected in jobs
        }
        for future in concurrent.futures.as_completed(futures):
            folder, asset, _ = futures[future]
            result = future.result()
            records.append(
                {
                    "folder": folder,
                    "name": asset["name"],
                    "url": asset["browser_download_url"],
                    "github_digest": asset.get("digest"),
                    **result,
                }
            )

    for release in releases:
        release["assets"] = sorted(
            (entry for entry in records if entry["folder"] == release["folder"]),
            key=lambda entry: entry["name"],
        )
    MANIFEST.write_text(json.dumps({"releases": releases}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {MANIFEST.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
