# Code signing policy

**Proposed policy for future Windows releases.** PhotoSweep currently distributes source only. There is no official signed Windows download or approved signing provider. Treat any purported installer from a public mirror as unverified.

The proposed author, reviewer of outside changes and release approver is [Shivam7280](https://github.com/Shivam7280). Review changes to source, dependency pins, packaging and workflows before release. Use multi-factor authentication for repository and signing access. Require explicit approval for each signing request, verify the build against reviewed source and check the publisher, timestamp and checksums before distributing a signed build.

PhotoSweep processes files locally. It does not send personal media or scan results to a service. Users choose their sources and destinations. A cloud sync client may upload exports placed in a synced directory according to its own settings. Separately installing Python packages can contact the package host. No user library is used for release tests.

The private Windows setup creates a per-user installation, Start menu shortcut and uninstall registration. Close PhotoSweep, then remove **PhotoSweep** from Windows Settings under Apps. The earlier **PhotoSweep (Python)** edition has its own entry. Separately managed Python environments, user exports and history can remain. Do not delete original media as part of removal.

Report suspicious distributions through the [security reporting procedure](SECURITY.md).
