# REST API engineering runbook

## Idempotent payment intents

An idempotent payment-intent API should accept an idempotency key, persist the first result, and return the same result for safe retries. The key scope, expiration, and conflict behavior must be explicit in the API contract.

## Auditability

Payment state transitions should emit an audit record containing the request ID, actor, timestamp, previous state, and next state. Avoid placing payment secrets or full credentials in logs.

## Review checklist

Review authorization boundaries, retry behavior, duplicate requests, partial failures, observability, migration safety, and integration-test coverage before approving the implementation plan.
