# Third-party review · 0.8.0

**Release decision: prepare a source-only release. Hold the Windows binaries.** PhotoSweep's own code and synthetic classifier are GPL-3.0-only. That choice does not relicense third-party components. The source archive contains the project, model, build recipe and reference license texts. It does not bundle Python wheels, a compiler, a frozen application or third-party source trees.

## Findings from the local Windows build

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
