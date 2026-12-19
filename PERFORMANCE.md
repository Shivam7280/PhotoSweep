# Windows performance measurements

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
