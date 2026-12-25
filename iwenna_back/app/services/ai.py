"""
The built-in AI. It runs llama-server on this computer only for as long as it is needed,
with one model in memory, and nothing it reads leaves the computer.
"""

import json
import logging
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil
import requests
from flask import current_app

from app.models import setting
from app.services import model_files
from app.utils.offers import OFFERS
from app.utils.prompt_action import SCHEMA, WORK_TYPES, build_prompt
from app.utils.text_action import contains_quote, plain_sentence

# Load the model once instead of twice, and keep no old answers. For the large model this is the
# difference between 6 GB and 10 GB of memory. An older engine ignores names it does not know.
SAVE_MEMORY = {"LLAMA_ARG_LOAD_MODE": "none", "LLAMA_ARG_CACHE_RAM": "0"}
START_SECONDS = 300
READ_SECONDS = 300

logger = logging.getLogger(__name__)


class AI_Error(Exception):
    """The AI cannot be used. The message says what to do about it."""


def find_server():
    """Where llama-server is: the path in .env, then the PATH, then where winget puts it."""
    chosen = current_app.config["LLAMA_SERVER"]
    if chosen:
        return chosen if Path(chosen).is_file() else None
    found = shutil.which("llama-server")
    if found:
        return found
    winget = Path(os.getenv("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    if os.getenv("LOCALAPPDATA") and winget.exists():
        for pattern in ("Links/llama-server.exe", "Packages/*llama*/**/llama-server.exe"):
            for path in winget.glob(pattern):
                return str(path)
    return None


def chosen_model():
    """The model picked in Settings, or the other one when only that one is downloaded."""
    picked = setting.read()["model"]
    for key in (picked, *(key for key in model_files.MODELS if key != picked)):
        if model_files.is_ready(key):
            return key
    return None


def check_answer(lead, answer):
    """Turn the AI's answer into a reading, or None when it cannot be trusted."""
    try:
        answer = json.loads(answer)
        quote, work_type, offer = answer["quote"], answer["work_type"], answer["offer"]
    except (ValueError, KeyError, TypeError):
        return None
    if work_type not in WORK_TYPES or offer not in {*OFFERS, "none"} or not isinstance(quote, str):
        return None
    # The AI may only quote what is really in the source.
    source = f"{lead['title']} {lead['project']} {lead['text']}"
    if not contains_quote(quote, source):
        return None
    summary = answer.get("summary")
    summary = plain_sentence(summary) if isinstance(summary, str) else ""
    if lead["source"] == "sec" and work_type == "software":
        offer = "none"
    return {
        "quote": quote.strip(),
        "summary": summary,
        "work_type": work_type,
        "offer": offer,
    }


class AI_reader:
    """Use as `with AI_reader(model) as reader`, so the AI always stops afterwards."""

    def __init__(self, model):
        self.model = model
        self.process = None
        self.log = None
        self.pid_file = None
        self.key = secrets.token_hex(16)
        self.url = f"http://127.0.0.1:{current_app.config['LLAMA_PORT']}"
        # This address is on this computer, so a proxy set for the internet must not be used.
        self.session = requests.Session()
        self.session.trust_env = False
        self.session.headers["Authorization"] = f"Bearer {self.key}"

    def __enter__(self):
        server = find_server()
        if not server:
            raise AI_Error("The AI engine is not installed. Run setup.ps1 again.")
        config = current_app.config
        data_dir = Path(config["DATA_DIR"])
        data_dir.mkdir(parents=True, exist_ok=True)
        self.pid_file = data_dir / "ai.pid"
        self.stop_leftover()
        self.log = (data_dir / "ai.log").open("w", encoding="utf-8", errors="replace")
        command = [
            server,
            "--model", str(model_files.model_path(self.model)),
            "--host", "127.0.0.1",
            "--port", str(config["LLAMA_PORT"]),
            "--ctx-size", "2048",
            "--parallel", "1",
            "--threads", str(config["AI_THREADS"] or max(1, (os.cpu_count() or 4) // 2)),
            "--device", "none",
        ]  # fmt: skip
        flags = 0
        if sys.platform == "win32":
            # No extra window, and other programs go first.
            flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
        try:
            self.process = subprocess.Popen(
                command,
                stdout=self.log,
                stderr=subprocess.STDOUT,
                creationflags=flags,
                env={**os.environ, "LLAMA_API_KEY": self.key, **SAVE_MEMORY},
            )
            self.pid_file.write_text(str(self.process.pid))
            self.wait_until_ready()
        except OSError as error:
            self.stop()
            raise AI_Error("The AI engine could not start. Run setup.ps1 again.") from error
        except BaseException:
            self.stop()
            raise
        return self

    def __exit__(self, *_):
        self.stop()

    def stop_leftover(self):
        """If Iwenna was killed during a run, its AI may still be holding memory. Stop it."""
        try:
            leftover = psutil.Process(int(self.pid_file.read_text()))
            if leftover.name().startswith("llama-server"):
                leftover.kill()
                leftover.wait(20)
        except (OSError, ValueError, psutil.Error):
            pass

    def wait_until_ready(self):
        limit = time.monotonic() + START_SECONDS
        while time.monotonic() < limit:
            if self.process.poll() is not None:
                raise AI_Error("The AI engine stopped while starting. See iwenna_data/ai.log.")
            try:
                if self.session.get(f"{self.url}/health", timeout=5).status_code == 200:
                    return
            except requests.RequestException:
                pass
            time.sleep(1)
        raise AI_Error("The AI model took too long to load. Try the small model.")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.pid_file.unlink(missing_ok=True)
        if self.log:
            self.log.close()

    def read(self, lead):
        """Returns {quote, summary, work_type, offer}, or None when the answer did not pass the checks."""
        if self.process.poll() is not None:
            raise AI_Error("The AI engine stopped. See iwenna_data/ai.log.")
        try:
            answer = self.session.post(
                f"{self.url}/completion",
                json={
                    "prompt": build_prompt(lead),
                    "json_schema": SCHEMA,
                    "temperature": 0,
                    "n_predict": 200,
                    "cache_prompt": True,
                },
                timeout=READ_SECONDS,
            )
        except requests.RequestException as error:
            raise AI_Error("The AI stopped answering. See iwenna_data/ai.log.") from error
        if answer.status_code in (401, 403):
            raise AI_Error("Another program is using the AI's port. Change LLAMA_PORT in .env.")
        if answer.status_code != 200:
            logger.warning("ai_read_failed status=%s", answer.status_code)
            return None
        reading = check_answer(lead, answer.json().get("content", ""))
        return {**reading, "model": self.model} if reading else None
