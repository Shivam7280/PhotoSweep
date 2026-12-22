"""Inspect the three private, non-solid Inno builds locally. Never upload or log matches."""
from collections import Counter
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "dist/private/PhotoSweep-0.8.0-Windows-x64-Online.exe"
PREVIOUS = "dist/private/PhotoSweep-0.8.2-Windows-x64-Python.exe"
CANDIDATE = "dist/private/PhotoSweep-0.8.4-Windows-x64-Python.exe"
INVENTORY = "build/online/inventory.json"
PINS = {
    BASELINE: "3c02f1ec855aa5a29b7495d6115aafd1d2bcf6b516c5abae5d57a2d6b072990f",
    PREVIOUS: os.environ.get("PREVIOUS_SHA256", ""),
    CANDIDATE: os.environ.get("CANDIDATE_SHA256", ""),
}
RULES = {
    "profile": r"[a-z]:[\\/]users[\\/]|[\\/](?:home|users)[\\/][a-z0-9_.-]+[\\/]",
    "email": r"[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    "private_key": r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----",
    "token": r"github_pat_[\w]{25,}|gh[pousr]_[\w]{25,}|(?:AKIA|ASIA)[A-Z0-9]{16}|"
             r"xox[baprs]-[\w-]{10,}|sk-[\w-]{24,}|eyJ[\w-]{15,}\.[\w-]{12,}\.[\w-]{10,}",
    "credentials": r"https?://[^/\s:@]+:[^/\s@]+@|(?:password|passwd|api[_-]?key|secret|"
                   r"access[_-]?token|authorization)['\x22]?\s*[:=]\s*['\x22]?[^\s'\x22]{6,}",
    "metadata": r"GPSLatitude|GPSLongitude|geoDataExif|\b\d{3}-\d{2}-\d{4}\b",
}


def findings(data, *, engine=False):
    local = [str(ROOT), ROOT.as_posix(), str(Path.home()), Path.home().as_posix()]
    local += [os.environ.get(k, "") for k in ("USERNAME", "COMPUTERNAME")]
    found = set()
    for text in (data.decode("latin1"), data.decode("utf-16-le", "ignore"),
                 data[1:].decode("utf-16-le", "ignore")):
        if engine:
            # Inno's built-in help includes the switch name and a literal placeholder.
            text = re.sub(r"(?i)/password=(?=\x00|password\r?\n| command-line)", "", text)
        if any(value.casefold() in text.casefold() for value in local if len(value) >= 4):
            found.add("local_identity")
        for label, pattern in RULES.items():
            if re.search(pattern, text, re.I | re.ASCII):
                found.add(label)
    return sorted(found)


def unpack(data):
    # Specific to these pinned Inno builds. Reject changed compression or unknown chunks.
    for marker in re.finditer(b"zlb\x1a", data):
        pos = marker.end()
        if pos >= len(data) or data[pos] != 6:
            raise ValueError("Unexpected LZMA2 properties")
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                                        filters=[{"id": lzma.FILTER_LZMA2, "dict_size": 1 << 23}])
        content = decoder.decompress(data[pos + 1:], max_length=2_000_001)
        if not decoder.eof or len(content) > 2_000_000:
            raise ValueError("Incomplete or oversized installer member")
        yield content


def inspect(data, manifest):
    if sha256(data).hexdigest() != manifest["installer_sha256"]:
        raise ValueError("Setup hash mismatch")
    expected = Counter(manifest["payload"].values())
    seen = Counter()
    flags = Counter(findings(data, engine=True))
    for content in unpack(data):
        seen[sha256(content).hexdigest()] += 1
        flags.update(findings(content))
    if not expected or expected != seen:
        raise ValueError("Payload hash or membership mismatch")
    return {"sha256": manifest["installer_sha256"], "payloads": seen.total(), "findings": dict(flags)}


def main():
    if not re.fullmatch("[a-f0-9]{64}", PINS[CANDIDATE]):
        raise ValueError("Set CANDIDATE_SHA256 to the independently reviewed installer digest")
    if not re.fullmatch("[a-f0-9]{64}", PINS[PREVIOUS]):
        raise ValueError("Set PREVIOUS_SHA256 to the independently reviewed 0.8.2 installer digest")
    folder = ROOT / "build/online/checks"
    folder.mkdir(parents=True, exist_ok=True)
    report, files = {}, {}
    for name, index in (
        (BASELINE, "build/online/baseline080.json"),
        (PREVIOUS, "build/online/baseline082.json"),
        (CANDIDATE, INVENTORY),
    ):
        manifest = json.loads((ROOT / index).read_bytes())
        if manifest["installer_sha256"] != PINS[name]:
            raise ValueError("Review changed installer pin")
        files[name] = (ROOT / name).read_bytes()
        report[Path(name).name] = inspect(files[name], manifest)
    print(json.dumps(report, indent=2))
    (folder / "privacy.json").write_text(json.dumps(report, indent=2), encoding="ascii")
    if any(row["findings"] for row in report.values()):
        raise SystemExit("Review potential private data locally")
    if manifest["signing"] != "unsigned":
        raise ValueError("Separate approval required for signed trials")
    files[INVENTORY] = json.dumps({k: manifest[k] for k in ("payload", "installer_sha256", "signing")},
                                 sort_keys=True).encode()
    if findings(files[INVENTORY]):
        raise ValueError("Review inventory")
    archive = folder / "validation.zip"
    with zipfile.ZipFile(archive, "w") as kit:
        for name, data in files.items():
            kit.writestr(zipfile.ZipInfo(name), data)
    print("Private kit SHA-256", sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
