# Candidate threat model

## Trust boundary
This standalone library/CLI trusts its local operator and explicitly supplied configuration. Input contents and external outputs are untrusted data. No credentials, private infrastructure or account data are included.

## Threats
Cross-namespace disclosure, untrusted prompt-like records, corrupt or incompatible database, excessive writes or retrieval payload, unexpected TTL/deletion behavior.

## Implemented controls
Trusted caller selects namespace; database predicates before search/export/delete; strict version and limits; explicit ingestion; structured context item marked untrusted; bounded record/namespace/search/context length; POSIX restrictive creation, reject obvious unsafe files.

## Residual limitations
Caller authorises scopes and protects directory/ACLs, including on Windows. Local SQLite is not encrypted by the application; logical deletion/expiry cannot promise physical erasure or remove backups. Content remains untrusted even when local. Search is lexical, not factual verification.

Prior to stable release, review controls against the exact candidate, dependency provenance, operating environment and remaining findings. No security certification is claimed.

## Portable integration refinement

Atomic explicit portable restore of the package's own exported records. Preserves namespace, ID and TTL; replay, conflict, expiry and capacity tests. No third-party memory database migration, external backend, automatic ingestion or authentication. Only explicit operator-controlled inputs are accepted; fixtures are synthetic. This change does not expand the trust boundary or qualify a live deployment.
