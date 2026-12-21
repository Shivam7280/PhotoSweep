# Windows signing review

PhotoSweep v0.8.2 is a source-only release. The earlier application-only 0.8.1 setup remains private and unsigned. Keep test binaries, checksums and logs private. The only authorized hosted test uses a temporary, unpublished input in an isolated private repository. No workflow signs or publishes the installers.

## Recommendation for a solo maintainer

Use a stable, publicly trusted Authenticode publisher identity for a public Windows download. Check what verified name users will see before enrollment. An individual may need to publish their legal name. An unsigned installer cannot authenticate the publisher. A self-signed certificate is only appropriate for managed tests that already trust it. Never direct users to install a root certificate or disable Windows protections.

| Option | Decision factors |
| --- | --- |
| CA-issued code signing certificate | The opt-in local build supports a key exposed by the provider through CurrentUser/My. Confirm individual availability, subscriber identity, hardware or managed key requirements, renewal and timestamp service with the provider. |
| Microsoft Artifact Signing Public Trust | Managed signing avoids keeping an exportable key in this repository. [Microsoft's eligibility criteria](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) currently limit individuals to the US and Canada. Check availability before deciding. Its [SignTool integration](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations) uses a separate provider and needs a dedicated verification policy for rotating short-lived certificates. The current local-store option does not implement that provider. |
| Unsigned pilot | Keep it private. A SHA-256 checksum detects a changed file relative to a trusted digest. It does not authenticate the author. |

Review the publisher name, cost and renewal process before buying. No purchase or enrollment is required for local unsigned tests. [Microsoft SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) may still warn about a new signed file. Avoid promises about reputation or EV certificate behavior.

## SignPath Foundation assessment

Eligibility is unconfirmed. The [Foundation's draft conditions](https://signpath.org/terms) and [application](https://signpath.org/apply) distinguish a free service account from signing under the Foundation's publisher identity. No application or request for a signature has been made.

- PhotoSweep has maintained, documented [GPL-3.0-only](https://opensource.org/license/gpl-3.0) source and [public releases](https://github.com/Shivam7280/PhotoSweep/releases). The releases are source-only. The terms require a prior release in the intended signing format. Ask whether the first Windows installer can qualify before applying. Keep the unvalidated setup private.
- The Foundation evaluates reputation and control for executable projects. There is little public adoption evidence yet. The draft gives no guaranteed acceptance threshold. Provide verifiable release history, community activity and genuine usage information when available.
- Confirm acceptance of the exact [Inno Setup engine license](licenses/Inno-Setup.txt) and all distributed components under the open-source requirements. Permission to redistribute an engine and eligibility for this service are separate questions. The application-only package excludes the Python runtime, wheels and optional external tools. Never submit upstream tools or libraries for signing as PhotoSweep.
- Confirm MFA on both services, repository ownership, contributor review and who approves each signing request. Confirm how the proposed solo maintainer roles are handled. Keep the [Code signing policy](CODE_SIGNING_POLICY.md) linked from the home and download pages. Add the required provider attribution only after acceptance. Review user-visible installation changes, removal instructions and privacy terms.
- Use a source-verifiable automated build from reviewed, versioned packaging inputs, enforce product name and consistent version metadata, and require manual approval. Agree with the provider on handling both the Inno uninstaller and final setup. Running previously built files through the private test workflow provides no build provenance. The Windows store integration below is independent of SignPath.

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

Run both [installation trials](WINDOWS_TESTING.md) on the resulting bytes. Pass the same expected signer and trusted tool to the harness. Verify the installed uninstaller as well as the setup. Recheck after any signing, rebuild, certificate change or modification. Keep an independent copy of the approved installer checksum for the release decision.
