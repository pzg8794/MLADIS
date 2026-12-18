"""Guest access to the last verified, local Airbnb projection. Never starts SSH."""
import json
import os
from pathlib import Path
import subprocess
import time

from django.conf import settings

from .calendar_paid import private_bytes, require

LABEL = "com.mladis.gmail-pull"


def folder():
    root = getattr(settings, "MLADIS_GUEST_ROOT", "")
    if not root and settings.MLADIS_CALENDAR_ROOT:
        root = Path(settings.MLADIS_CALENDAR_ROOT).expanduser().with_name(".mladis-guests")
    if not root or not Path(root).is_absolute():
        return None
    return Path(root) / "prepared"


def configured():
    path = folder()
    return bool(path and (path / "pipeline.key").is_file())


def snapshot():
    from cryptography.fernet import Fernet, InvalidToken
    path = folder()
    try:
        data = json.loads(private_bytes(path / "pipeline.json"))
        cipher = Fernet(private_bytes(path / "pipeline.key"))
        require(time.time()-7200 <= data["through"] <= time.time()+60)
        return data, json.loads(cipher.decrypt(data["snapshot"].encode()))
    except InvalidToken:
        raise ValueError("Invalid Gmail snapshot") from None


def refresh(start=False):
    # One fixed, non-privileged launchd job; no request-derived parameters.
    path = folder()
    require(configured())
    status = path / "pull.json"
    last = json.loads(private_bytes(status)) if status.exists() else {}
    if start and time.time()-last.get("at", 0) >= 15 and not (
            last.get("pending") and time.time()-last["at"] < 300):
        subprocess.run(["/bin/launchctl", "kickstart", f"gui/{os.getuid()}/{LABEL}"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True, timeout=5)
        return {"pending": True, "after": last.get("at", 0)}
    if last.get("pending") and time.time()-last["at"] < 300:
        return {"pending": True}
    # The first poll may still see the previous failure during interpreter startup.
    if not last.get("ok") or last.get("through", 0) < time.time()-7200:
        result = subprocess.run(["/bin/launchctl", "print", f"gui/{os.getuid()}/{LABEL}"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=5)
        if result.returncode == 0 and any(
                line.strip() == b"state = running" for line in result.stdout.splitlines()):
            return {"pending": True}
    require(last.get("ok"))
    data, batch = snapshot()
    require(data["through"] == last["through"])
    return {"at": last["at"], "through": data["through"], "queued": len(data.get("queue", {})), "review": batch["review"], "count": len(batch["rows"])}
