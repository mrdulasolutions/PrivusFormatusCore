# ADR 001 · Optional device management v1

The implemented portion is the local metadata projection in protocol.py. It performs no enrollment, persistence, signing, network request, remote command or file transfer. No REST, MCP or A2A interoperability is claimed.

## Profiles and permitted data

The default standalone profile rejects all management projection. An isolated site may authorize client-initiated sync only after enrollment. Disconnected transfers emit a bundle payload only. No automatic failover between profiles. Reject unknown fields and unconstrained values. Administrators must grant a subset of system, accelerator, app and backend version, job state, model count and assurance status. Values are constrained by FIELDS. Treat device identity as sensitive and scoped to one tenant. No prompts, credentials, paths, documents, training records, names, raw logs or command fields.

## Planned wire contract

1. A local administrator supplies a tenant trust root, pinned origin and short-lived single-use enrollment invitation. The device generates a random UUIDv4 per tenant and a non-exportable key in the platform credential store. Bind the public key to a signed proof of possession and an enrollment challenge. Require local consent. Revoke that credential on unenrollment and erase pending metadata.
2. Use mutually authenticated TLS and exact pinned host, port and path rules. No redirects. Clients pull a versioned desired state with a bounded interval, jitter, exponential backoff and cursor. Submit only authorized metadata, versioned aggregate assurance counts and selected audit codes. All exchanges include tenant, device, monotonic sequence, schema, expiry and a replay-resistant request ID. Authenticate before accepting any state. Return generic status codes without model content.
3. For isolated and removable-media updates, verify an independently pinned signer, target, schema, expiry, monotonic policy version, hash, size and license before staging. Device policy may narrow locally authorized capabilities. Never accept a shell command, arbitrary URL, script, remote tool invocation, executable hook or privilege escalation. Software updates require the platform installer and independent release trust.
4. Persist the last verified policy atomically. When disconnected, continue only locally authorized operations within that policy. On expiry or rollback attempts freeze managed changes, uploads and publication. Standalone clients never need a server. Recovery requires an authenticated local administrator and a newer signed policy.
5. Inventory by immutable artifact digest and explicit per-field grants is future work. Device status, model transfers and publication require separate scopes. Central approval cannot override a failed local quality gate or source permission.

Test tampering, stale policy, cross-tenant replay, wrong device, revocation, expiry, timeout, redirects, denied metadata and media rollback before enabling transport.
