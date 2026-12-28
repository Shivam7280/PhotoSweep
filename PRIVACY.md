# PhotoSweep privacy

PhotoSweep works locally. It does not sign in to an account, transmit photos, call cloud AI services, collect telemetry or discover cloud quotas. The standalone installer works offline. Source installation can contact a package index. Choose local folders outside sync services. An external sync client may upload files independently.

Scans read media and JSON sidecars. OCR uses a local subprocess. Review results, destinations and selections last for the session. Scan history stores scan times, counts, byte totals and skipped counts in a per-user SQLite database. Use **Scan history** to clear those rows. Uninstall preserves application data. Clearing rows is not secure erasure.

Export requires confirmation. Output media can retain private metadata, including GPS. A manifest can include filenames, dates, sizes and hashes. Keep it private. Only new copies can receive requested date repairs. Cancelled jobs may leave incomplete staging folders. Review those locally. Do not upload the manifest or incomplete folders.

Keep backups. Use synthetic reproductions for support. Never attach personal filenames, screenshots, databases, logs or media to public issues. See [SECURITY.md](SECURITY.md) for private reporting.
