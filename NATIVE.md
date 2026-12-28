# Windows dependency evidence

## Standalone 1.0.0 candidate

**Distribution decision — hold the Windows binary.** The original private build pulled native dependencies from unrelated programs on the packaging workstation. A matching hash to a local DLL establishes its origin only. The current source limits the PyInstaller search path, checks the collection table before the first self-test and repeats this check before signing or compiling. It requires the same Python environment for freezing and packaging. The separate OCR payload uses its own approved hash list. These checks do not validate licensing, static dependencies, completeness of notices or final artifact provenance.

- The AV codec library imports x264 and x265. The OpenCV FFmpeg plugin matches the upstream digest discussed below. Require the exact corresponding source, patches and build materials or use reviewed replacement builds. Follow [FFmpeg guidance](https://ffmpeg.org/legal.html) and the applicable [GPL terms](https://www.gnu.org/licenses/gpl-3.0.en.html#section6).
- The shipped Qt plugins include [Qt Virtual Keyboard](https://doc.qt.io/qt-6/qtvirtualkeyboard-index.html), whose open-source license is GPLv3. A PySide package notice cannot establish the license of every Qt module. Review Qt PDF, plugins, third-party credits and corresponding source for the exact binaries. Preserve applicable [Qt replacement rights](https://www.qt.io/development/open-source-lgpl-obligations).
- The English OCR worker imports libtiff, which imports [JBIG-KIT](https://www.cl.cam.ac.uk/~mgk25/jbigkit/). Review the precise linked build and compatible terms separately from the [engine](https://github.com/tesseract-ocr/tesseract/blob/5.4.0/LICENSE) and [trained data](https://github.com/tesseract-ocr/tessdata/blob/main/LICENSE). Include notices and required source for the complete transitive dependency set. Hash lists alone are insufficient.
- Verify the actual source and terms of [Microsoft runtime files](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files), compiler support libraries, scientific wheels, interpreter, bootloader, bundled data and installer engine. Retain attribution and review each changed binary after rebuilding. Only reviewed source and recipes belong in a source-only archive.


## 0.8.1 application-only installer

The original automatic retrieval path is retired. Setup no longer includes the package lock or provisioner. It neither fetches nor embeds the reviewed wheels. Fresh installation checks a user-managed interpreter. Upgrading the private 0.8.0 Python edition uses its existing installed runtime. Review [the current scope](THIRD_PARTY.md) separately from the historical build below. Do not distribute the frozen or original online installer.

## Historical 0.8.0 online and frozen builds

This review covers the Windows x64 CPython 3.12 wheels in [the runtime lock](tools/windows-runtime.txt). Recheck when the platform, package version, wheel hash or build changes. The public GitHub release remains source-only. The local Python installer includes the project's source and model and requires a separate interpreter. It asks permission to fetch upstream packages. Never attach the wheel directory, installed runtime or frozen build to the public release.

## PyAV 19.1.0

The Windows wheel contains avcodec 63 and both libx264 and libx265 DLLs. The frozen PE audit confirmed imports of those DLLs. The wrapper's BSD-3-Clause metadata and the library's reported LGPL version are inadequate for classifying the entire build.

1. The [wheel workflow](https://github.com/PyAV-Org/PyAV/blob/v19.1.0/.github/workflows/tests.yml) invokes fetch-vendor.py. Its [vendor configuration](https://github.com/PyAV-Org/PyAV/blob/v19.1.0/scripts/ffmpeg-latest.json) names [pyav-ffmpeg 9.1-2](https://github.com/PyAV-Org/pyav-ffmpeg/releases/tag/9.1-2). GitHub reports SHA-256 `955d0c0c90d60f57909252b73d8b27b7174d4d154257d30d49206c6730700a65` for ffmpeg-windows-x86_64.tar.gz. This is upstream metadata. A byte-for-byte reproduction of the repaired wheel has not been established.
2. The [vendor patch](https://github.com/PyAV-Org/pyav-ffmpeg/blob/a1718a8d6fdda25fde23b3fa20a38e97f73d21cb/patches/ffmpeg.patch) moves libx264 and libx265 from EXTERNAL_LIBRARY_GPL_LIST to EXTERNAL_LIBRARY_VERSION3_LIST. The [build script](https://github.com/PyAV-Org/pyav-ffmpeg/blob/a1718a8d6fdda25fde23b3fa20a38e97f73d21cb/scripts/build-ffmpeg.py) enables both on Windows x64. The [vendor manifest](https://github.com/PyAV-Org/pyav-ffmpeg/blob/a1718a8d6fdda25fde23b3fa20a38e97f73d21cb/README.md) identifies x264 revision 0480cb05fa188d37ae87e8f4fd8f1aea3711f7ee and x265 4.3.
3. A configure patch does not grant rights. [FFmpeg's guidance](https://ffmpeg.org/legal.html) calls out libx264 specifically. Do not represent this stack as LGPL-only. For a frozen release obtain an independently reviewed compatible build and its full source and build materials. Prefer a minimal decoder build that omits external encoders. Exercise the ZIP video reader and timestamp tests against any replacement.

## OpenCV headless 5.1.0.95

The 41,171,968-byte cv2/opencv_videoio_ffmpeg510_64.dll has SHA-256 `939bb62c07dd6884fef14d31bd423aee1be8f6a08cac599593b73540b8e3c326`. Its Git blob ID `b869975b5fbb2197b4c0f455724de86b3d336cdf` matches [the 64-bit upstream plugin](https://github.com/opencv/opencv_3rdparty/tree/11bef4e1575a7f3c1577e726c1d7845ea02bce45/ffmpeg). The [OpenCV 5.1.0 pin](https://github.com/opencv/opencv/blob/5.1.0/3rdparty/ffmpeg/ffmpeg.cmake) also matches the wheel's plugin checksum.

The companion ffmpeg/5.x_20261026_src branch points to [build scripts at 7e0f58e](https://github.com/opencv/opencv_3rdparty/tree/7e0f58e459a06b8a9ae6247923d619d24582fe79/ffmpeg). The download script lists FFmpeg n9.0.2, OpenH264 v2.7.0, libvpx v1.17.0 and AOM v3.15.0. The MinGW script uses static FFmpeg linkage inside this plugin. This locates the upstream recipe. The source package, patches and relinking materials have not been reproduced or delivered. PhotoSweep uses OpenCV for image processing. For future frozen builds prefer omitting the optional video plugin and testing the result.

## Other components and publication decision

The [component register](THIRD_PARTY.md) covers Qt, scientific libraries, Python, MSVC, the packaging tools and separately installed programs. Essentials still contains Qt plugins, QML and supporting binaries. Consult [Qt's obligations](https://www.qt.io/development/open-source-lgpl-obligations) for any distribution. Preserve all original notices, identify the exact module sources, and verify users can replace the relevant libraries. License metadata alone cannot cover statically linked code. Review codec patent issues separately where applicable.

- **Frozen setup** remains ineligible. Neither the download scripts nor the wheel audit constitute a complete corresponding-source distribution. The Python edition does not authorize shipping these dependencies in a frozen installer.
- **Python setup** avoids embedding the runtime. Its remaining review concerns the automated retrieval of these exact packages, applicable terms in the intended distribution jurisdictions, and the installer engine notices. If the retrieval method cannot be cleared, switch to independently provisioned prerequisites or reviewed replacement builds. Never treat a passing self-test as license clearance.
- Keep the [release gates](RELEASE.md) open until the relevant review and Windows tests are recorded. Recheck the upstream sources when the wheel audit changes.
