# Roadmap

1. **Local inventory — implemented.** Scan a folder tree, inspect counts, browse files and review local summaries.
2. **Takeout import — implemented for folders and ZIP files.** Combine multiple exports, associate JSON sidecars, retain provenance and report missing or ambiguous matches.
3. **Duplicate review — implemented.** Size, SHA-256 and byte comparison verify exact groups. Pillow, ImageHash and PyAV with FFmpeg identify similar photos and sampled video pairs for manual review.
4. **Image review — implemented.** Local English OCR and a bundled ONNX classifier flag screenshots and documents. Quality checks, reasons, previews and reversible dismissals support human review. Broader real-world validation and multilingual OCR remain future work.
5. **Timeline recovery — implemented.** Reconcile Takeout, ExifTool, FFprobe and filename evidence. Review conflicts and preview year, month or day folders with optional UTC conversion. Original media stays untouched.
6. **Export and distribution — implemented locally.** Plan whole-file allocations within manual account quotas, review selections, produce verified account collections for re-upload and recheck manifests. Live quota discovery and direct cloud transfers remain outside the local workflow. Any future network transfer requires explicit consent.

7. **Release engineering — local candidate.** Windows x64 packaging, benchmark tooling, GPL-3.0-only licensing and GitHub documentation.

8. **First source release — prepared locally.** Isolated Windows installation and upgrade testing, native library inventory and allowlisted source packaging. Clean-OS validation and binary clearance remain open.

9. **Public source distribution.** GitHub repository, Windows checks and versioned source releases with checksums.

10. **Windows installer preparation.** Validate the private Python-based setup, audit upstream wheels, and keep the frozen build on hold. Finish clean Windows checks and distribution review before publication.

11. **Application-only installer.** Fresh setup with a user-managed environment and in-place upgrade from the private 0.8.0 Python edition. Clean-OS and signing decisions remain open.

12. **Source release preparation.** Verify v0.8.1 source, runtime isolation, shortcut launch and upgrade behavior. Keep the binary private until clean Windows testing and final review.

Follow the [release checklist](RELEASE.md) for a source-only release. Keep installers private until the binary gate is complete.
