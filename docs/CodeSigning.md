# Code signing policy

Releases are compiled by the repository's Windows GitHub Actions workflow. The maintainer reviews source changes and the successful build before publishing a release. The launcher and StartupMap are project binaries. Python and Keystone are upstream components with separate licenses and are excluded from project signing.

SignPath integration is not configured. If accepted, configure the SignPath project, artifact rules and a human signing approver before publishing signed builds. Enable multi-factor authentication on GitHub and SignPath. Review every signing request and verify its source commit. The project makes no claim of SignPath approval.
