# Windows signing review

PhotoSweep v0.8.6 is a source-only pre-release. The private Phase 26 installer is unsigned. Its 0.8.5 upgrade changes follow the source tag. Before distributing any binary, repeat installation, both 0.8.5 and 0.8.2 upgrade layouts, startup and removal on clean Windows 10 and 11 with the exact signed build. Verify the publisher and trusted timestamp on setup and the installed uninstaller. The Windows certificate store check found no usable signing certificate and no approved timestamp endpoint is configured. Production signing and clean consumer Windows validation remain pending. Keep binaries, checksums and logs private. Hosted installer tests use a temporary unpublished input in an isolated private repository. No workflow signs or publishes the installers.

## Recommendation for a solo maintainer

Use a stable, publicly trusted Authenticode publisher identity for a public Windows download. Check what verified name users will see before enrollment. An individual may need to publish their legal name. An unsigned installer cannot authenticate the publisher. A self-signed certificate is only appropriate for managed tests that already trust it. Never direct users to install a root certificate or disable Windows protections.

| Option | Decision factors |
| --- | --- |
| CA-issued code signing certificate | The opt-in local build supports a key exposed by the provider through CurrentUser/My. Confirm individual availability, subscriber identity, hardware or managed key requirements, renewal and timestamp service with the provider. |
| Microsoft Artifact Signing Public Trust | Managed signing avoids keeping an exportable key in this repository. [Microsoft's eligibility criteria](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) currently limit individuals to the US and Canada. Check availability before deciding. Its [SignTool integration](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations) uses a separate provider and needs a dedicated verification policy for rotating short-lived certificates. The current local-store option does not implement that provider. |
| Unsigned pilot | Keep it private. A SHA-256 checksum detects a changed file relative to a trusted digest. It does not authenticate the author. |

Review the publisher name, cost and renewal process before buying. No purchase or enrollment is required for local unsigned tests. [Microsoft SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) may still warn about a new signed file. Avoid promises about reputation or EV certificate behavior.

## SignPath Foundation assessment

**As of 21 December 2026, eligibility is unconfirmed.** The [draft conditions](https://signpath.org/terms) apply separate tests to free service access and signing under the Foundation's publisher identity. No application has been submitted, no endorsement is claimed and no signing service was enabled.

| Requirement | Evidence and remaining action |
| --- | --- |
| Maintenance and documentation | [PhotoSweep](https://github.com/Shivam7280/PhotoSweep) has three stable source releases through [0.8.2](https://github.com/Shivam7280/PhotoSweep/releases/tag/v0.8.2). The release page describes functionality, installation and limitations. |
| Prior release and reputation | All public releases are source-only. There is no public installer release in the requested format. Ask whether the Foundation will consider a first Windows release and what evidence it accepts. The project has limited evidence of adoption and the draft sets no numerical acceptance threshold. Keep all private builds private. |
| Components | PhotoSweep code and the synthetic model use [GPL-3.0-only](https://opensource.org/license/gpl-3.0). The setup excludes the Python runtime, wheels and optional external tools. It contains the Inno Setup engine and its [license](https://jrsoftware.org/files/is/license.txt). Confirm the Foundation accepts that license and the exact installer components under its open-source criteria. Redistribution permission alone cannot answer this. Do not request signatures for third-party tools. |
| Disclosure and controls | The README and v0.8.2 download page link the [Code signing policy](CODE_SIGNING_POLICY.md). It describes local processing, installation changes, removal and the proposed roles. Confirm MFA on both services, ownership, outside contributor review, solo approval arrangements and manual authorization of every signature. Add provider attribution only after acceptance. |
| Build origin | Phase 18 uses a local build with packaging changes after the source tag. A future public build needs a reviewed matching source revision. The private runner checked the prebuilt EXE. [SignPath origin verification](https://docs.signpath.io/origin-verification/) requires a trusted build. Its [GitHub connector](https://docs.signpath.io/trusted-build-systems/github) checks workflow provenance and artifact storage. All jobs leading to an OSS signing request must run on GitHub-hosted agents. Arrange a source-built pipeline that preserves confidentiality before enabling any artifact transfer. |
| Binary controls | The setup metadata was checked for PhotoSweep and 0.8.2. Require matching metadata restrictions in SignPath, establish a process for signing the Inno uninstaller and setup, then verify the approved publisher, timestamp and final bytes. The local Windows certificate-store option is independent of this service. |

### Questions for a future application

The maintainer may use these questions when requesting clarification through [SignPath Foundation](https://signpath.org/apply). No installer, project token or private log is needed for the inquiry.

1. Can the Foundation assess a first Windows installer backed by three source releases and private automated installation evidence? Which reputation evidence would be useful?
2. Is the unmodified Inno Setup 7.1.1 engine acceptable, and how should its generated uninstaller be approved before compiling and signing the outer installer?
3. Can one maintainer act as author, reviewer of outside work and signing approver? Which private GitHub build arrangements satisfy origin verification without exposing unsigned files?

## Local store configuration

Keep the private profile in ignored `build/signing-review/current-user.json`. Its four fields are `store` set to `CurrentUser/My`, `sign_tool` pointing to the trusted SDK executable, `certificate` containing the approved public thumbprint and `timestamp` containing an approved HTTPS RFC 3161 URL. The last two are null until selected. The profile never contains a signing key, password or token.

Run `.\.venv\Scripts\python.exe tools/online.py --check-signing` for a read-only preflight. A missing identity or timestamp must fail. A valid local chain is only one part of the decision to trust the publisher. Only with separate approval, use `tools/online.py $compiler --sign-with-store` with the repository Python. The explicit arguments below are an alternative. A failed compilation or verification leaves the previous candidate in place.

## Authorized signing procedure

Only after the owner selects a certificate and authorizes its use, use a trusted workstation, PowerShell 7, the reviewed Inno compiler and a [Microsoft Windows SDK SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool). Keep tokens, secrets, private keys and service configuration outside the working tree and command line. Ensure the selected certificate has a trusted chain, code signing usage, a usable private key and sufficient validity. Check the timestamp provider's documented HTTPS RFC 3161 endpoint. Do not supply credentials in the URL.

The ordinary private build stays unsigned. The signed path requires all three explicit options below. The variables stand for reviewed local paths, the approved public certificate thumbprint and the timestamp service URL. The tool never exports a key or accepts a PFX password. The SignTool /sha1 parameter selects a certificate by thumbprint. The file and timestamp digests both use SHA-256.

~~~powershell
& .\.venv\Scripts\python.exe tools/online.py $compiler --sign-tool $sdkTool --certificate $publisherThumbprint --timestamp $timestampEndpoint
if ($LASTEXITCODE) { throw 'Signed build failed' }
~~~

[Inno Setup signing](https://jrsoftware.org/inno-setup/documentation/topic_setup_signtool.htm) runs during compilation so that [the uninstaller and temporary copies](https://jrsoftware.org/inno-setup/documentation/topic_setup_signeduninstaller.htm) can be signed too. Inno writes a separate unins000.msg language file when the uninstaller is signed. The signed trial checks that file, its removal and protection of an existing file on upgrade. Re-signing only a finished outer EXE leaves its internal uninstaller unchanged. The build checks the Microsoft tool before invoking it and checks setup after compilation before recording its digest. If anything fails, discard the result from consideration. Never pair it with a previous digest or inventory.

The [verification helper](tools/verify-signature.ps1) requires embedded Authenticode, a valid Windows trust result, the exact expected publisher certificate and a timestamp. SignTool verify /pa /all /tw must exit zero. It checks the reviewed SDK table for one SHA-256 RFC 3161 signature. Treat different tool output or additional signatures as a reason to review the verifier. Check trust on a clean system without private roots. A valid local trust result alone does not demonstrate public trust.

Run all four [installation trials](WINDOWS_TESTING.md) on the resulting bytes. Pass the same expected signer and trusted tool to the harness. Verify the installed uninstaller as well as the setup. Recheck after any signing, rebuild, certificate change or modification. Keep an independent copy of the approved installer checksum for the release decision.
