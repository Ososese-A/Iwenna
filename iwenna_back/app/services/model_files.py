"""
The two AI models. Each is downloaded once, in the background, from the Settings screen.
A stopped download carries on where it left off, and every file is checked before it is used.
"""

import hashlib
import logging
import shutil
import threading
from pathlib import Path

import requests
from flask import current_app

HOST = "https://huggingface.co/mradermacher"
MODELS = {
    "large": {
        "label": "Large (9B)",
        "about": "Sorts more accurately. Uses about 6 GB of memory while it reads.",
        "file": "Huihui-Qwen3.5-9B-abliterated.Q4_K_M.gguf",
        "url": f"{HOST}/Huihui-Qwen3.5-9B-abliterated-GGUF/resolve/"
        "419ca34f424adbd9276c09e0271cb6b718e8da1d/Huihui-Qwen3.5-9B-abliterated.Q4_K_M.gguf",
        "bytes": 5627045248,
        "sha256": "ea1858ef4dc4b648b8dbb44612962a0333e945060dd0545ac0f28d7c4416e4b3",
    },
    "small": {
        "label": "Small (4B)",
        "about": "Reads faster and uses about 3.5 GB of memory. Makes more sorting mistakes.",
        "file": "Huihui-Qwen3.5-4B-abliterated.Q4_K_M.gguf",
        "url": f"{HOST}/Huihui-Qwen3.5-4B-abliterated-GGUF/resolve/"
        "9d3aebb998fcf084086a3d1c60c31035fcfbf8e1/Huihui-Qwen3.5-4B-abliterated.Q4_K_M.gguf",
        "bytes": 2707514688,
        "sha256": "423f10b6ec2d99c3378143d7cd3b80eb4887b3ed92103103ac59173b404f4f7c",
    },
}
SPARE_BYTES = 2_000_000_000

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_downloads = {}


class Download_Error(Exception):
    pass


def model_path(key):
    return Path(current_app.config["MODELS_DIR"]) / MODELS[key]["file"]


def is_ready(key):
    # Only a checked file gets its final name, so the name and size are enough here.
    path = model_path(key)
    return path.exists() and path.stat().st_size == MODELS[key]["bytes"]


def describe():
    return [describe_one(key) for key in MODELS]


def describe_one(key):
    model = MODELS[key]
    part = part_path(model_path(key))
    download = _downloads.get(key, {})
    ready = is_ready(key)
    done = model["bytes"] if ready else (part.stat().st_size if part.exists() else 0)
    return {
        "key": key,
        "label": model["label"],
        "about": model["about"],
        "bytes": model["bytes"],
        "bytes_done": done,
        "status": "ready" if ready else download.get("status", "paused" if done else "missing"),
        "error": "" if ready else download.get("error", ""),
    }


def part_path(path):
    return path.with_name(path.name + ".part")


def start_download(key):
    path = model_path(key)
    with _lock:
        if is_ready(key) or _downloads.get(key, {}).get("status") in {"downloading", "checking"}:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        part = part_path(path)
        left = MODELS[key]["bytes"] - (part.stat().st_size if part.exists() else 0)
        if shutil.disk_usage(path.parent).free < left + SPARE_BYTES:
            gigabytes = (left + SPARE_BYTES) / 1e9
            raise Download_Error(f"This needs {gigabytes:.0f} GB of free space on the disk.")
        download = {"status": "downloading", "error": "", "stop": threading.Event()}
        _downloads[key] = download
    threading.Thread(target=_run, args=(MODELS[key], path, download), daemon=True).start()


def stop_download(key):
    if key in _downloads:
        _downloads[key]["stop"].set()


def remove(key):
    if _downloads.get(key, {}).get("status") in {"downloading", "checking"}:
        raise Download_Error("Pause the download first.")
    path = model_path(key)
    for file in (path, part_path(path)):
        file.unlink(missing_ok=True)
    _downloads.pop(key, None)


def _run(model, path, download):
    try:
        finished = fetch(model, part_path(path), download["stop"])
        if not finished:
            download["status"] = "paused"
            return
        download["status"] = "checking"
        if file_sha256(part_path(path)) != model["sha256"]:
            part_path(path).unlink()
            raise Download_Error("The file arrived damaged, so it was deleted. Try again.")
        part_path(path).replace(path)
        download["status"] = "ready"
    except (Download_Error, OSError, requests.RequestException) as error:
        logger.warning("model_download_failed kind=%s", type(error).__name__)
        download["status"] = "failed"
        download["error"] = (
            str(error)
            if isinstance(error, Download_Error)
            else "The download stopped. Press Carry on to continue."
        )


def fetch(model, part, stop):
    """Download into the .part file, carrying on from what is there. False when it was paused."""
    done = part.stat().st_size if part.exists() else 0
    if done > model["bytes"]:
        part.unlink()
        done = 0
    if done == model["bytes"]:
        return True
    headers = {"Range": f"bytes={done}-"} if done else {}
    with requests.get(model["url"], headers=headers, stream=True, timeout=(15, 60)) as answer:
        if answer.status_code == 429:
            raise Download_Error("The download site is busy. Wait a few minutes, then carry on.")
        if answer.status_code not in (200, 206):
            raise Download_Error(f"The download site answered {answer.status_code}.")
        # A site that ignores the Range header sends the whole file again.
        with part.open("ab" if answer.status_code == 206 else "wb") as file:
            for chunk in answer.iter_content(1024 * 1024):
                if stop.is_set():
                    return False
                file.write(chunk)
    if part.stat().st_size != model["bytes"]:
        raise Download_Error("The download ended early. Press Carry on to continue.")
    return True


def file_sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
