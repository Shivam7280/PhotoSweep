# Security and privacy

Use the latest source release for reproductions. No supported maintenance branches have been established.

## Private reporting

[Report a vulnerability privately](https://github.com/Shivam7280/PhotoSweep/security/advisories/new). If it is unavailable, open a public issue asking for a private reporting channel without describing the vulnerability. Do not include real media, account identifiers, access tokens, personal paths, database files or raw Takeout sidecars.

Include a minimal synthetic reproduction, version, operating system and observed impact in the private report.

## Local boundaries

Use trusted media, separate output folders and up-to-date optional tools. PhotoSweep reads metadata and invokes local decoders. It has no account login, analytics or direct uploads. OS folder history and third-party sync tools operate independently. Export manifests contain filenames and dates. Store them privately. A checksum detects changes relative to a trusted manifest and does not authenticate a download.

The first public release contains source only. Do not treat a Windows installer as an approved public release. No release signing identity is configured. Verify a release's origin before running it. Do not disable Windows security controls to run an unsigned candidate.
