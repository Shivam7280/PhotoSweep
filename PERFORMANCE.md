# Windows performance measurements

## Phase 22 two-account migration rehearsal

Three separate Windows x64 Python 3.12 processes ran the same generated pilot with English OCR, local ONNX classification, ExifTool and FFprobe. Use the [migration guide](MIGRATION.md) for a desktop rehearsal. To repeat the measured workflow with the development environment, run the following command three times.

```powershell
.\.venv\Scripts\python.exe tools/pilot.py --benchmark
```

| Stage | Median |
| --- | ---: |
| Import two ZIPs and match ten sidecars | 0.077 s |
| Exact and visual comparison | 3.130 s |
| Image review | 12.603 s |
| Recover dates and plan chronological paths | 18.544 s |
| Allocate two destinations | 0.001 s |
| Copy and verify | 0.977 s |
| Reread both manifests and check files | 0.173 s |

The stage totals for individual runs were 36.168, 35.288 and 34.579 seconds. The median was 35.288 seconds for ten inputs, about 17 inputs per minute on this small workload. Each stage has its own median. Sampling the Python process and children every 50 ms gave peak working sets of 179, 181 and 174 MiB. These samples can miss short peaks or count shared memory twice. Fixture preparation, desktop interaction and uploads are outside the measurement. An earlier run during concurrent testing failed the image review assertion. The cause was not isolated. All three dedicated repeats passed with additional diagnostic checks.

Excluding two exact copies reduced 7,745,989 bytes of source media to 4,548,360 bytes across eight exported files. The 3,197,629 bytes saved (41.3%) exclude ZIP compression, manifests and filesystem overhead. The two destinations used 3,197,381 of 5,000,000 bytes and 1,350,979 of 3,000,000 bytes. Keeping both versions of the similar pair was intentional. The savings depend on these generated duplicate sizes. Measure the actual libraries separately before planning capacity.

### Larger synthetic workload

One separate run of the 100,000-entry benchmark below passed all checks during concurrent local development. It scanned 5,000 PNGs in 0.162 s and performed exact and visual analysis in 200.808 s. ZIP import with 20,000 sidecars took 9.318 s. Filtering took 0.066 s, flat preview 3.889 s, sidecar-only Timeline 6.305 s, snapshot 0.865 s and allocation 0.723 s. Copying and verifying 1,000 files took 79.866 s. Peak Python process working set reached 330.9 MiB. This run used a restricted filesystem environment. It does not measure full-library OCR or original video throughput. Start small and allow time for the date and image review stages.

## Historical development runs

Two local runs used Windows x64, Python 3.12.10 and synthetic media only. Run 1 measured the original export planning path. Run 2 used the 0.7.0 candidate during packaging. Other work on the same machine can affect timings. These are observations, not guarantees or a controlled comparison.

| Operation | Run 1 | Run 2 |
| --- | ---: | ---: |
| Scan 5,000 local PNG files | 0.130 s | 0.111 s |
| Exact and visual analysis of those files | 38.545 s | 38.988 s |
| Import 100,000 ZIP media entries and 20,000 JSON sidecars | 9.737 s | 10.666 s |
| Filter by a filename fragment | 0.046 s | 0.045 s |
| Build a flat export preview | 3.748 s | 3.166 s |
| Reconcile sidecar dates and plan paths | 6.378 s | 6.009 s |
| Snapshot Timeline paths | 0.629 s | 0.780 s |
| Distribute 100,000 files over three accounts | 0.653 s | 0.771 s |
| Copy and verify 1,000 archived files | 21.358 s | 25.063 s |
| Peak Python process working set | 311.9 MiB | 311.1 MiB |

The 100,000-entry workload validates counts, matches, preview sizes, allocations and the verified exported file count. The folder workload uses 256 unique 96×72 PNGs repeated to reach 5,000 files. The visual stage compares one representative per exact group. The ZIP stores uncompressed entries. The timer excludes fixture creation and removal. Timeline timings use Takeout evidence without launching ExifTool or FFprobe per item. Memory includes retained stages in the same process, excluding system cache and other processes.

Building a flat preview took several seconds, so it now runs only when opening Export and is reused until the library or Timeline changes. Initial planning can still pause the interface. Full-resolution originals, compressed large videos, OCR at scale, libraries of entirely distinct images and slow external drives need separate testing.

## Repeat locally

From a clean checkout with Python 3.12 and the release extra installed, run the following in PowerShell.

```powershell
.\.venv\Scripts\python.exe tools/benchmark.py --count 100000
```

The script uses its own temporary tree and accepts no media path. Allow time for filesystem cleanup after the measurements print.

## Phase 26 installed rehearsal

The private 0.8.6 Python installation used a dedicated 64-bit Python 3.12 environment. An offscreen desktop run exercised all eight pages against two generated archives. A separate timed engine run used the installed modules with the same ten-item scenario and the test monitor. It matched ten sidecars and found two cross-account duplicate groups, one similar pair, one screenshot, one document and four quality flags.

| Stage | Seconds |
| --- | ---: |
| Takeout import | 0.10 |
| Duplicate analysis | 5.07 |
| Image review with English OCR | 10.92 |
| Date recovery | 14.29 |
| Allocation | <0.01 |
| Export and verification | 0.80 |
| Recheck | 0.21 |

The measured stages took 31.40 seconds in total. Sampled peak memory across the process tree was about 182 MiB. Excluding two exact copies reduced exported media from 7,745,989 to 4,548,360 bytes. Both destinations passed verification. The eight copied files retained their bytes, six month folders matched the recovered dates and all eight modification times matched. Both JPEGs retained their original EXIF data. The source archives kept their hashes and modification times.

This small synthetic sample intentionally includes duplicates. It cannot predict a personal library's runtime, savings or date display after re-upload.
