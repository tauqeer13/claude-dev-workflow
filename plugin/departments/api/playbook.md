# API playbook

Applies to: HTTP, RPC, GraphQL or event interfaces that other code or other teams call; backend
service boundaries. Runs on: `dev-workflow:builder` (model by `Size`; a public interface is never
`straightforward`).

Checklist:
1. Contract first: the schema or spec changes in the same task as the code, and tests run
   against the contract, not only the handler.
2. Backward compatible by default: no removed field, narrowed type or new required input in an
   existing version. A breaking change gets a new version and a written deprecation date.
3. Every write that a client may retry takes an idempotency key or is naturally idempotent.
4. Every route checks who is calling and what they may touch; errors use one documented shape
   and never leak internals.
5. Each new endpoint logs a request id, its latency and its outcome, so a failure can be traced.
6. Split a service only when a measured need (scale, ownership, failure isolation) asks for it.

Done when: the contract and the code agree, the compatibility check passes against the last
released version, and auth and error cases have tests.
