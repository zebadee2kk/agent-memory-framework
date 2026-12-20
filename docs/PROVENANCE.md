# Candidate provenance

The implementation is a new portable first-party candidate based on the public project specification and lessons from earlier component assessments. No existing private repository file, configuration, runtime data, git history or third-party application source was copied into this candidate. It is not represented as a byte-for-byte extraction, an upstream fork, or feature parity with any internal tooling.

Runtime dependencies: Python standard library only. Build uses setuptools and wheel, consumed as development/build tools rather than bundled application code. GitHub CI references pinned checkout and setup-python actions. GitHub metadata and licence text at exact upstream refs were reviewed as MIT: pypa/setuptools v84.2.1 (LICENSE blob 1bb5a44356f00884a71ceeefd24ded6caaba2418), pypa/wheel 0.48.0 (LICENSE.txt blob a31470f14c5978d5fcc3bc173b8399b6c9a6443f), actions/checkout 11bd71901bbe5b1630ceea73d27597364c9af683 (LICENSE blob a67dca8b4f65d6bd351f6b1e333ce2cd84d843a5), actions/setup-python a26af69be951a213d495a4c3e4e4022e16d87065 (LICENSE blob a426ef259d6c5d705e9c1405075c3b318093c65e). None of their source is included in this package. Reconfirm dependency and licence metadata as part of final review. Source/author rights, exact publication scope and owner licence choice are separate review gates.

The maintainer approved the MIT licence for this portable implementation after the component provenance review. The licence is distributed in LICENSE and package metadata. Stable release sign-off remains separate.

## Portable integration refinement

The added implementation and fixtures are newly authored against the existing public package contracts. No private repository files, data, credentials, deployment details or third-party source copied. No new runtime or build dependencies. Direct extraction of operational implementations remains a separate provenance and approval decision.
