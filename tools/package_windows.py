"""Compile the audited self-contained Windows edition. No credentials in source."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from online import (PROFILE, ROOT, VERSION, check_engine, check_store, signing_options,
                    store_settings, verify_signature)
from audit_bundle import verify_native_inputs
from source_release import check_output


def compile_setup(compiler, profile=None):
    compiler = compiler.resolve(strict=True)
    check_engine(compiler)
    verify_native_inputs(ROOT)
    app = ROOT / "build/candidate/PhotoSweep/PhotoSweep.exe"
    if app.resolve() != app or app.stat().st_nlink != 1:
        raise ValueError("Linked application executable")
    definition = ROOT / "tools/installer.iss"
    if f'#define AppVersion "{VERSION}"' not in definition.read_text("utf-8-sig"):
        raise ValueError("Installer version differs from project")
    setup = ROOT / f"dist/PhotoSweep-{VERSION}-Windows-x64-Setup.exe"
    sidecar = setup.with_suffix(".exe.sha256")
    for output in (setup, sidecar):
        check_output(output)
        if output.exists():
            raise FileExistsError("Use a new private workspace for a new candidate")
    options = []
    if profile:
        tool, cert, url = store_settings(profile)
        options = signing_options(tool, cert, url)
        if not options:
            raise ValueError("Production signing requires an approved profile")
        check_store(tool, cert)
        subprocess.run([tool, "sign", "/s", "My", "/sha1", cert, "/fd", "SHA256",
                        "/tr", url, "/td", "SHA256", app], check=True)
        verify_signature(app, tool, cert)
    setup.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=setup.parent) as temp:
        subprocess.run([compiler, "--quiet", "--no-ide-signtools", "--output-dir=" + temp,
                        *options, definition], cwd=ROOT, check=True)
        staged = Path(temp) / setup.name
        if profile:
            verify_signature(staged, tool, cert)
        digest = sha256(staged.read_bytes()).hexdigest()
        staged.rename(setup)
    with sidecar.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{digest}  {setup.name}\n")
    print("Signed" if profile else "PRIVATE UNSIGNED", setup.name, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("--sign-with-store", type=Path, nargs="?", const=PROFILE)
    args = parser.parse_args()
    compile_setup(args.compiler, args.sign_with_store)
