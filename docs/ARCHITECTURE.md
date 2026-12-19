# Architecture

Caller authenticates and selects namespace → SQLiteMemory validates and persists versioned records → scoped live records only → lexical score/tie-break → bounded, explicitly untrusted context fragments. Explicit deletion/export and TTL lifecycle; optional alternate implementations must meet MemoryBackend contract.

## Boundaries

- Python standard-library runtime with explicit inputs and interfaces; no operation against private systems.
- Synthetic examples and tests; no automatic integration discovery.
- Prefer explicit safe defaults, bounded resource use, deterministic behavior, and boring JSON/Python interfaces.
- Supported public capabilities and limits are defined in README; future work requires a separate reviewed change.
