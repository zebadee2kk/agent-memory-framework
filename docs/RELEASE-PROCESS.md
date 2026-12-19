# Release and maintenance process

Maintainer: Richard Ham. GitHub Issues are for public-safe bugs, feature requests and questions; see SECURITY.md for vulnerability reporting. No support SLA or external integration guarantee is implied.

1. Freeze the candidate tree and compare its full file inventory to the reviewed source allowlist. Review source, tests, documentation, metadata and built archives; no secrets, private config or production data are permitted.
2. Run the clean-wheel tests, examples, dependency checks and independent regression qualification. Record exact candidate commit/tree and supported platform evidence. Resolve outstanding roadmap scope and acceptance, including any explicitly approved deferrals, in the programme issue.
3. Obtain maintainer stable-release approval and change the package and documented version to 1.0.0 with release notes. Rebuild and requalify the exact stable revision; never relabel an old candidate wheel.
4. Merge through the normal reviewed PR and CI gates. Tag the accepted main commit and publish release notes plus SHA-256 of distributed archives; independently check download, installation and demo from published bytes. No package-index publication is implied.
5. For a serious defect, suspend recommendations, announce affected version and safe mitigation without sensitive details, mark the affected release withdrawn or superseded where supported, and prepare a reviewed corrective version. Do not silently rewrite tags or release assets. Consumers should pin a known qualified version and back up local data before upgrades; roll back by installing the last accepted package in a clean environment. There is no prior stable version at the initial launch.
