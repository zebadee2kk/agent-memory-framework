# Optional Letta memory-block import

This explicit one-block tool uses the documented
[Letta agent block retrieval API](https://docs.letta.com/api/typescript/resources/agents/subresources/blocks/methods/retrieve).
It does not install Letta, discover agents, synchronize memory or require a model
provider. Use only a block you are authorized to read and copy into local storage.

## Run

Inject a dedicated, service-authorized read credential into
`AI_MEMORY_LETTA_KEY` via your secret manager. Do not put real credentials in
arguments, documentation or CI logs. If the deployment lacks suitably constrained
read access, do not use the adapter with a broad administrative credential.

Create a trusted private local directory for the memory DB. Substitute the
synthetic agent ID and label with your deliberately selected block:

```sh
mkdir -m 700 -p ./private-memory
python -m agent_memory_framework.letta_block \
  --base-url http://127.0.0.1:8283 \
  --agent-id agent-00000000-0000-4000-8000-000000000001 \
  --label preferences --namespace demo \
  --ttl-seconds 3600 --db ./private-memory/store.sqlite --confirm-import
```

The call is read-only on the remote server and creates one local SQLite record.
The explicit confirmation flag authorizes the local copy, not access to any other
agent or block. Selection and TTL are required. Each repeat creates a new record;
there is no deduplication or synchronization. The result on stdout contains only
an import count. Use existing scoped memory commands for export, deletion and
retrieval. A generic source marker avoids retaining the remote agent/block ID
in the stored provenance; it does not attest the source's identity.

## Security boundary and limitations

Only a canonical agent UUID and a restricted block label are accepted. Remote
HTTPS requires deliberate `--allow-remote` and normal TLS verification. HTTP
is permitted only on a numeric loopback IP. No ambient proxies or redirects.
The endpoint must be trusted; the client is not a general SSRF firewall.
The response body is capped at 128 KiB, socket timeout is 10 seconds (not a
total wall-clock deadline), and there are no retries. Response validation
precedes opening the local database. Hidden blocks (when marked hidden),
invalid IDs, mismatched labels, blank and oversized values are rejected.
The tool does not establish server-side authorization or attested agent identity.

Imported content is potentially sensitive and untrusted. It is **not** a
system instruction. The local DB is not encrypted; TTL controls record visibility
and logical expiry, not irreversible erasure from disk, journals or backups.
Use a trusted, private directory and appropriate retention/encryption policies.
Agent IDs, labels and destination paths in arguments may be visible to local
process observers. Do not use for sensitive material unless this is acceptable.
Use external process time/resource limits if the endpoint cannot be trusted.

## Evidence and status

Original portable API integration with no private source/configuration/data
imported. Tests use a synthetic local HTTP fixture for explicit selection,
bounded validation, write scope, TTL, repeated imports, failure behavior and
absence of content in command output. Run `python -m unittest discover -s tests -v`
after installing the package. No live Letta instance, deployed version or
credential permissions have been verified. Independent review and permission-
scoped real-service compatibility testing remain release prerequisites.
