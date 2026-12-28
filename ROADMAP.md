# Roadmap

## 1.0.0 release decision

The private standalone candidate adds a camera time zone, stricter document evidence, opt-in date embedding and an offline runtime. Remaining acceptance work covers two authorized real Takeout copies, a supervised Google Photos timeline check, native distribution clearance, trusted signing, clean consumer Windows tests and explicit publication approval. No optional cloud integration is required.

## Delivery history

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

13. **Source publication.** v0.8.1 is public on GitHub with passing Windows checks, source ZIP and checksum.

14. **Windows validation and signing.** Private application-only setup, local upgrade and reinstall trials, publisher verification and a clean Windows test kit. Clean Windows 10/11 testing and signing with an approved identity are pending.

15. **Private Windows automation.** The private Windows Server workflow passed the actual fresh and upgrade installers under a standard account. Keep production signing, SignPath eligibility, clean Windows 10/11 trials and approval of the final release separate.

16. **0.8.2 source release.** Review the source archive against Git, validate branch and tag checks, then verify the published source ZIP and checksum. Windows binaries remain private.

17. **Private 0.8.2 installer validation.** The earlier build passed fresh installation, 0.8.0 upgrade and 0.8.1 removal and replacement tests. Clean consumer Windows images, production signing and the provider eligibility decision remain outstanding.

18. **In-place 0.8.1 upgrades.** The private 0.8.2 candidate passed automated tests for standalone and inherited installations on Windows 11 and under a standard account on Windows Server. Keep the first public installer pending until the matching source, clean-system results, publisher identity and final signed bytes are reviewed.

19. **0.8.3 source-only pre-release.** Audit the private upgrade tooling, tighten source packaging and verify the published source and checksum. Production signing and clean Windows 10 and 11 tests remain pending.

20. **Private 0.8.3 Windows trial.** Support registered 0.8.2 upgrades, test generated migrations across two accounts and verify optional timestamp restoration on new copies. A dedicated branch verified English OCR in CI. Signing, clean client Windows trials and release review remain pending.

21. **0.8.4 source-only pre-release.** Integrate the two-account migration tests and optional copy times. Require the full Windows suite on the release commit and tag, then verify the published ZIP and checksum.

22. **Private migration readiness.** Inspect the desktop workflow and rehearse two generated accounts. Verify copy integrity, capture times, quota allocation and the 0.8.3 upgrade. Keep the real-library pilot, production signing and clean Windows trials separate.

23. **0.8.5 source-only pre-release.** Ship the two-account rehearsal, date-aware duplicate review and multi-folder verification. Validate all 115 tests on the release commit and tag. Keep Windows binaries private.

24. **Private 0.8.5 Windows setup.** Validate standalone and inherited 0.8.4 upgrades, preserve existing user data and keep private binaries outside synced directories. Repeat clean-system checks on a future signed build.

25. **0.8.6 source-only pre-release.** Include the 0.8.4 upgrade checks and require all 126 tests on the release commit and tag. Publish only the reviewed source ZIP and checksum.

26. **Private 0.8.6 migration rehearsal.** Check fresh setup and in-place upgrades from 0.8.5 and 0.8.2. Verify data preservation, prepare a dedicated local runtime and rehearse with two synthetic accounts before any personal trial.

Follow the [release checklist](RELEASE.md) for a source-only release. Keep installers private until the binary gate is complete.
