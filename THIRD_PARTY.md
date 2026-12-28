# Windows distribution review for 1.0.0

## Standalone candidate · private only

The Windows x64 build packages CPython 3.12 and libraries recorded in the local bundle inventory. It includes [tzdata](https://pypi.org/project/tzdata/) 2026.6 with its license notices, PySide6, PyAV, OpenCV, ONNX Runtime, Pillow, numerical libraries and the synthetic classifier. The packaging script copies the interpreter license and discovered package notices. The separate OCR folder holds [Tesseract](https://github.com/tesseract-ocr/tesseract), [English language data](https://github.com/tesseract-ocr/tessdata/blob/main/LICENSE) and the native libraries required by this build. A hash list is included. Retain the Apache-2.0 notices and review the individual dependency licenses before distribution.

The frozen codec inventory confirms imports of x264 and x265. The outstanding [native findings](NATIVE.md) still apply. Verify complete corresponding source, build materials, Qt replacement rights, compiler runtime rights and all notices on the exact shipping build. A successful private test grants no clearance to publish. The source package includes code and build recipes only, with no third-party runtime payloads.

## Historical Python editions

**Earlier private Python candidate.** The 0.8.1 installer distributes PhotoSweep source, the synthetic classifier, a trainer, project documentation, license texts and two setup checks (a Python script and baseline hashes). PhotoSweep code and model use GPL-3.0-only. Keep the license, source and notices together. The baseline hashes identify earlier files without distributing them.

The unmodified [Inno Setup](https://jrsoftware.org/) engine is copyright 1997–2026 Jordan Russell, portions copyright 2000–2026 Martijn Laan. Preserve its original copyright and website references in binary distributions. The matching [license](https://jrsoftware.org/files/is/license.txt) is installed in notices/Inno-Setup.txt. No commercial Qt license or patent rights are claimed.

Fresh setup accepts an independently maintained Python environment. The installer has no package manager, third-party download step, runtime archive or native application DLL payload. The upgrade checks the locally installed 0.8.0 runtime and leaves it in place. Its original packages and notices remain under runtime until uninstall. Existing 0.8.0 files remain covered by their original uninstall log. Never redistribute that directory. New installations leave the external environment untouched on removal.

This change removes automatic acquisition from the proposed installer. It does not relicense an upstream package, resolve historical codec distribution questions or clear frozen installers. Review the installer engine and actual payload again on every change. The public GitHub release remains source-only.

## Source distribution

The v0.8.6 source archive includes PhotoSweep source, tests, the trained model and its training script, packaging recipes, dependency names and checksums, and license documents. No dependency wheels, compiler or installer binaries are in that archive. The Inno Setup license is included verbatim for the packaging review. The GNU license texts are references. Keep this scope distinct from the historical builds below.

## Historical 0.8.0 review

### Retired online installer (private, 0.8.0 only)

The Python edition is a per-user online installer. Its payload is PhotoSweep source, documentation, license texts, the synthetic model and a list of upstream wheels with SHA-256 hashes. It is built with [Inno Setup](https://jrsoftware.org/), copyright 1997–2026 Jordan Russell, portions copyright 2000–2026 Martijn Laan. Keep the original [Inno Setup notices and web addresses](https://jrsoftware.org/files/is/license.txt) intact. This installer does not contain the build compiler, a Python interpreter, PyInstaller, third-party wheels or the frozen application directory.

The user provides Python 3.12 x64 and pip. With consent, setup asks pip to obtain 13 exact upstream wheels from files.pythonhosted.org. PyPI infrastructure receives normal network request information. No library or account data is needed. The runtime remains separate from PhotoSweep source under the installation directory. Its original notices can be read in the package directories and their *.dist-info folders. The wheels include native libraries. They remain subject to their own terms, even when installed by the user.

- The pinned PySide6 Essentials and Shiboken wheels declare LGPL-3.0-only, GPL-2.0-only or GPL-3.0-only. They contain commercial reference text. PhotoSweep claims no commercial rights. The online setup omits the PySide6 metapackage, Addons, PDF and WebEngine wheels. Essentials still contains additional plugins and QML.
- PyAV includes FFmpeg and x264/x265. OpenCV includes a separate media backend. This installation method does not change their contents. Do not mirror these wheels, embed them or treat the fetch step as legal clearance. See the codec review below.
- NumPy, SciPy, ImageHash, PyWavelets, Pillow, ONNX Runtime, packaging, protobuf and flatbuffers are also acquired from upstream. Keep all upstream notices. The PSF interpreter and its supporting libraries remain a separate prerequisite.
- The GNU texts under notices are references. To test a compatible replacement, close PhotoSweep, use a disposable installation and substitute a compatible library in runtime. Launch with the registered Python using `python -I -S -B launcher.py --self-test` from the installed folder. The application does not enforce signatures on locally replaced modules.

Before publishing, review the exact setup and its download mechanism, including whether the project would have distribution obligations for the fetched components. Where applicable provide matching source, patches, build instructions, notices and replacement instructions together with the release. If relying on upstream distribution is unsuitable, replace those components or obtain appropriate rights. Do not attach wheel caches to releases. The separate frozen build below remains blocked.

## Findings from the frozen Windows build

| Component | Evidence and action |
| --- | --- |
| Python 3.12.10 | Python license copied from the build interpreter. Review separately shipped OpenSSL, libffi, SQLite and Microsoft runtime DLLs. Verify redistribution rights and provenance against the [Microsoft redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files). |
| PySide6 and Shiboken 6.12.1 | Wheel metadata offers LGPL-3.0-only, GPL-2.0-only or GPL-3.0-only. Qt wheel notice files include commercial reference text. No commercial license is claimed. Identify licenses for the actual Qt modules and plugins, including PDF, QML, Quick and Virtual Keyboard. Supply matching source, notices and installation or relinking information as applicable. See [Qt's open-source obligations](https://www.qt.io/development/open-source-lgpl-obligations). |
| PyAV 19.1.0 | BSD-3-Clause applies to the Python wrapper. The FFmpeg DLLs and their dependencies require separate review. See the blocker below. |
| OpenCV headless 5.1.0.95 | Apache-2.0 and its third-party terms. The build reports a separate prebuilt FFmpeg with libavcodec 63.1.102. Identify that build's exact source and flags independently of PyAV. |
| NumPy 2.5.5, SciPy 1.18.1, PyWavelets 1.10.0 | BSD-family and additional component licenses. Preserve the included notices. Check BLAS, compiler runtime, Qhull and other embedded library provenance. |
| Pillow 13.0.0, ImageHash 5.0.3, ONNX Runtime 1.32.0 | MIT-CMU, BSD-2-Clause and MIT respectively. Include Pillow codec notices and the ONNX Runtime third-party notices. |
| psutil 7.2.2, packaging 26.4, protobuf 7.37.1, flatbuffers 26.12.11 | BSD-3-Clause, Apache-2.0 or BSD-2-Clause, BSD-3-Clause and Apache-2.0 respectively. Package notices accompany the local build. |
| PyInstaller 6.22.3 | Preserve the [bootloader exception and license](https://pyinstaller.org/en/stable/license.html). Inno Setup 7.1.1 builds the installer. The compiler itself is excluded. |
| Tesseract, ExifTool and FFprobe command-line tools | Separately installed by users. They are not part of the installer. |

## Codec blocker

The PyAV build reports libavcodec 63.24.100. The native license function reports LGPL version 3 or later. Its configuration enables libx264 and libx265 without an explicit enable-gpl flag. The actual avcodec DLL imports both encoder DLLs. [FFmpeg's external library documentation](https://ffmpeg.org/general.html) and [license guidance](https://ffmpeg.org/legal.html) make this material to redistribution. The wrapper metadata and the license function alone are insufficient evidence.

Before publishing binaries, obtain the exact builds, licenses, patches, sources and build recipes for the codecs and their dependencies, or replace the components with a verified compatible build. Confirm applicable redistribution terms and corresponding-source delivery for Qt and both FFmpeg distributions. Review the remaining native libraries and Microsoft runtimes. Regenerate the file inventory, rebuild and retest. Including license texts alone does not resolve these items.

## Reproduction

After freezing, run `python tools/audit_bundle.py build/candidate/PhotoSweep dist/bundle-audit.json` with the release environment. It records file sizes, SHA-256 digests, component versions and imported DLL names. The audit covers the app directory before Inno adds this document, the GNU reference texts and the uninstaller. It validates notice presence, not legal sufficiency. The classifier is generated locally by tools/train_classifier.py from synthetic examples.
