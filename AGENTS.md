# Contributor and agent working agreement

This repository is publicly visible, including all branches, draft PRs, issue comments, workflow logs and artifacts. It is a planned project, not a released implementation.

## Start work

1. Read [ROADMAP.md](ROADMAP.md) and programme issue #1. Select an open work package; check its dependencies and acceptance criteria. Record blockers instead of guessing.
2. Keep changes focused, minimal and portable. Prefer proven components with clear ownership and an independently useful interface over an unnecessary full-stack rewrite.
3. Before moving any private-origin component into this public repository, use a private/local staging workspace, an explicit file allowlist, ownership and third-party dependency/licence review, sensitive content and secret scanning, synthetic test data, and exact proposed content review. Confirm the maintainer has approved publication of that scope. Never rely on a public draft PR as an approval or privacy boundary.

## Engineering

- Establish a documented local validation command, deterministic fixtures, contract tests and failure/negative tests. CI should not require live paid accounts or real credentials. As implementations arrive, verify a clean install on the documented support matrix.
- Use versioned configuration/contracts, least privilege, bounded operations, clear errors and safe defaults. Treat external and agent-controlled inputs as untrusted. Avoid collecting prompts, memory contents, keys, agent identifiers or private operational information by default.
- Do not paste real code provenance records containing private identifiers, screenshots, raw runtime logs, operator data or secret values into public issues/PRs. Keep necessary detailed review evidence in a private location.
- Open a small PR against main, with issue reference, change rationale, public-safe tests and limitations. Do not mark any task complete on an assertion alone. Independent reviewer sign-off is required for the release candidate.
- Do not force-push, change repository visibility, credentials, settings, licence or release tags as part of routine task work. Maintainer approval is required for public implementation publication and v1.0 release.

See [release readiness](docs/RELEASE-CHECKLIST.md). If a capability cannot be verified, document the uncertainty and stop at the applicable gate.
