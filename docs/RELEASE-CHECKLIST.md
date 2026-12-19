# v1.0 release readiness checklist

**State: source RC qualified; broader stable scope and final stable sign-off pending.** Complete against the exact candidate revision. Track work in issue #1 and the roadmap. See docs/VALIDATION.md for the qualified source RC and CI links. A check is only complete with attributable evidence; public references must be reviewed for disclosure.

## Scope and provenance

- [ ] Candidate delivers the approved v1.0 scope only; non-goals and limitations documented.
- [ ] Candidate source and third-party dependencies have verified ownership/provenance, licence compatibility and required notices; maintainer licence choice recorded.
- [ ] Every public-origin transfer has been reviewed in private/local staging; complete intended tree, generated artifacts, metadata and intended published history checked for private material and secrets; exact candidate authorised.

## Functionality and security

- [ ] Memory contracts and persistent storage: issue #3 acceptance criteria independently verified.
- [ ] Retrieval, ranking and context assembly: issue #4 acceptance criteria independently verified.
- [ ] Memory lifecycle and privacy boundaries: issue #5 acceptance criteria independently verified.
- [ ] Adapters and retrieval evaluation: issue #6 acceptance criteria independently verified.
- [ ] Threat model and negative/failure tests match implementation; no unresolved critical/high security or other release-blocking findings.
- [ ] Default examples use fabricated records, read-only/least-privilege assumptions where relevant; credentials are not required for the default test path.
- [ ] Supported platform/runtime matrix, compatibility and known limitations verified and published truthfully.

## Distribution and quality

- [ ] Clean checkout and packaged artifact build/install independently of private systems; documented quickstart passes.
- [ ] Automated tests, local and CI gates, dependency and content safety checks pass; external CI outages handled as explicit blockers or equivalent independently verified checks, never fabricated success.
- [ ] README, diagram, API/config reference, examples, contribution guidelines, security reporting contact/process, CHANGELOG and release notes consistent with exact implementation.
- [ ] Reproducible metrics only; methodology and limitations included if benchmarks are shown.

## Candidate and launch

- [ ] Candidate revision is frozen; independent non-author reviewer records verification outcomes and defects. All release-blocking defects closed and revalidated.
- [ ] Maintainer accepts exact candidate, known limitations, licence and publication scope; release/withdrawal/rollback process and maintenance ownership documented.
- [ ] Version, tag, checksums/artifacts (as applicable) and release metadata match reviewed candidate. Verify download/install after publication.
- [ ] Announce only verified capabilities and point to public release. No private operational details or unverified claims.

Do not tag or announce v1.0 before sign-off. Record any failing gate and fix it, then requalify the changed revision.
