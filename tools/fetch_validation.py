"""Fetch the exact private trial bundle. The token is scoped to this step only."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen
from zipfile import ZipFile

REPO = os.environ.get("VALIDATION_REPOSITORY", "")
KIT = os.environ.get("KIT_SHA256", "")
BASELINE = "dist/private/PhotoSweep-0.8.0-Windows-x64-Online.exe"
PREVIOUS = "dist/private/PhotoSweep-0.8.1-Windows-x64-Python.exe"
CANDIDATE = "dist/private/PhotoSweep-0.8.3-Windows-x64-Python.exe"
INDEX = "build/online/inventory.json"
PINS = {
    BASELINE: "3c02f1ec855aa5a29b7495d6115aafd1d2bcf6b516c5abae5d57a2d6b072990f",
    PREVIOUS: os.environ.get("PREVIOUS_SHA256", ""),
    CANDIDATE: os.environ.get("CANDIDATE_SHA256", ""),
}


def unpack_verified(data, dest):
    if sha256(data).hexdigest() != KIT:
        raise ValueError("Private bundle integrity check failed")
    with ZipFile(BytesIO(data)) as z:
        if z.namelist() != [BASELINE, PREVIOUS, CANDIDATE, INDEX]:
            raise ValueError("Unexpected bundle members")
        files = {name: z.read(name) for name in z.namelist()}
    for name, pin in PINS.items():
        if sha256(files[name]).hexdigest() != pin:
            raise ValueError("Unexpected installer SHA-256")
    inventory = json.loads(files[INDEX])
    if inventory["installer_sha256"] != PINS[CANDIDATE] or inventory["signing"] != "unsigned":
        raise ValueError("Unexpected inventory")
    for name in (PREVIOUS, CANDIDATE):
        files[name + ".sha256"] = (PINS[name] + "\n").encode("ascii")
    for name, content in files.items():
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as f:
            f.write(content)


def download(url, mime, limit):
    request = Request(url, headers={"Accept": mime, "User-Agent": "PhotoSweep-validation"})
    request.add_unredirected_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    with urlopen(request, timeout=45) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Oversized response")
    return data


def main():
    asset = os.environ["ASSET_ID"]
    if not REPO or os.environ["GITHUB_REPOSITORY"] != REPO or not re.fullmatch(r"[1-9][0-9]{0,15}", asset):
        raise ValueError("Unexpected repository or asset id")
    if not all(re.fullmatch("[a-f0-9]{64}", pin) for pin in (KIT, *PINS.values())):
        raise ValueError("Missing or invalid private trial pins")
    api = "https://api.github.com/repos/" + REPO
    repo = json.loads(download(api, "application/vnd.github+json", 100_000))
    if repo.get("private") is not True or repo["full_name"] != REPO:
        raise ValueError("Private repository required")
    data = download(api + "/releases/assets/" + asset, "application/octet-stream", 8_000_000)
    unpack_verified(data, Path.cwd())
    print("Verified private input and all three installers", *PINS.values())


if __name__ == "__main__":
    main()
