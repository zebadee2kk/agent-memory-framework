# Agent Memory Framework — v1.0 delivery roadmap

A first portable 1.0.0rc1 source candidate is being prepared. **No stable implementation is released yet.** Version targets below are delivery gates, not a promise of published intermediate releases or a release date.

## Product objective

Reusable storage, retrieval and context assembly for AI agents with explicit adapters and privacy-aware boundaries.

### Proposed v1.0 scope

Standalone library or API, versioned records, persistent local storage and retrieval, scope isolation, deletion/export and reproducible synthetic evaluation.

### Explicit non-goals

Hosted multi-tenancy, autonomous self-modification, private conversation imports, compulsory cloud embedding or guarantees of factual correctness.

## Release candidate scope and remaining acceptance

SQLite schema v1 creation and exact schema refusal, case-sensitive namespaces, local API and synthetic retrieval evaluation. Migration from older or third-party databases and additional backend connectors are not shipped. The backend contract, failure behaviour and evaluation results are in [storage backends](docs/BACKENDS.md). Issue #3 retains the broader migration criteria. The original work packages remain open where broader acceptance has not been fulfilled. This candidate does not silently replace those requirements.

## Portable integration refinement (proposed candidate change)

Atomic explicit portable restore of the package's own exported records. Preserves namespace, ID and TTL; replay, conflict, expiry and capacity tests. No third-party memory database migration, external backend, automatic ingestion or authentication. Independent qualification and broader work package acceptance remain open.

## Programme and work packages

The programme is tracked in [issue #1](https://github.com/zebadee2kk/agent-memory-framework/issues/1). Work package IDs are stable; the version prefixes identify delivery stages. All packages begin open; completion requires the acceptance criteria in the issue.

| Work package | Target | Issue | Required outcome |
| --- | --- | --- | --- |
| MEM-01 | v0.1 | [#2](https://github.com/zebadee2kk/agent-memory-framework/issues/2) | Scope, provenance, architecture and engineering baseline |
| MEM-02 | v0.2 | [#3](https://github.com/zebadee2kk/agent-memory-framework/issues/3) | Memory contracts and persistent storage |
| MEM-03 | v0.3 | [#4](https://github.com/zebadee2kk/agent-memory-framework/issues/4) | Retrieval, ranking and context assembly |
| MEM-04 | v0.3 | [#5](https://github.com/zebadee2kk/agent-memory-framework/issues/5) | Memory lifecycle and privacy boundaries |
| MEM-05 | v0.4 | [#6](https://github.com/zebadee2kk/agent-memory-framework/issues/6) | Adapters and retrieval evaluation |
| MEM-06 | v0.9 | [#7](https://github.com/zebadee2kk/agent-memory-framework/issues/7) | Package, CI, documentation and reproducible beta |
| MEM-07 | v0.9 | [#8](https://github.com/zebadee2kk/agent-memory-framework/issues/8) | Independent release-candidate qualification |
| MEM-08 | v1.0 | [#9](https://github.com/zebadee2kk/agent-memory-framework/issues/9) | Stable v1.0 release, announcement and maintenance handover |

## Release gates

- **v0.1 — scope and architecture:** scope, ownership and licensing cleared for intended public code; threat model, interface boundaries, runtime support and validation baseline documented. No implementation publication before review and approval.
- **v0.2 — core alpha:** versioned contracts and core functionality validated using deterministic synthetic fixtures.
- **v0.3 — functional alpha:** domain capability and integration work packages satisfy behavioural and failure acceptance tests. An independent install does not need access to private systems.
- **v0.4 — operational hardening:** bounded failures, secure defaults, negative tests, privacy and telemetry boundaries established.
- **v0.9 — beta and release candidate:** package, install, documentation and CI validated; independently reviewed exact candidate. No automatic promotion from beta.
- **v1.0 — stable:** [release checklist](docs/RELEASE-CHECKLIST.md) fully satisfied, maintainer approval recorded and exact candidate published. Subsequent maintenance and support boundaries documented.

## Execution and governance

- Work in small, reviewable changes tied to the relevant work package. Dependencies must be satisfied before dependent acceptance gates close.
- The maintainer owns scope, publication/licence decisions and stable release approval. Implementers provide test evidence; an independent reviewer qualifies the candidate.
- Treat GitHub issues, branches, artifacts, logs and draft PRs as public. All private-origin material must be staged and reviewed outside this repository until its precise public scope is authorised. Do not copy internal history or configuration. Only synthetic fixtures and cleared examples are permitted.
- No live account, infrastructure or credentials required for the default test path. Optional external integrations must be explicit and bounded.
- Block, rather than waive, a failed release gate. Record only public-safe defect and validation information in public issues; sensitive evidence belongs outside this repository.
- Do not select a licence, claim production readiness, promise dates or tag a release until the relevant decision and evidence exist.

See [agent contributor guidance](AGENTS.md) and the [release readiness checklist](docs/RELEASE-CHECKLIST.md).
