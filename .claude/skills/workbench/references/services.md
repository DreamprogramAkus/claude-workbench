# Data and service changes

Identify the target environment from project configuration without printing secret values. Separate a local emulator, preview project and production. Check that browser code sees only client-safe configuration. Use the available service specialist when provider-specific behavior matters. Verify changing API details against the provider's current docs.

## Schema and authorization

Trace UI action → server route → session identity → policy → stored record. For Supabase verify the migration and row policies together. For Firebase check the rules and query shape together. Reproduce with disposable fixtures covering owner, different user, anonymous session and deleted or absent record. Test denial as well as success. Never use a privileged server credential to demonstrate a client permission.

Use an additive migration and explicit backfill/rollback plan for shared data. Test from empty and previously migrated states. Identify locks and irreversible steps before remote application. Keep production data out of demos and screenshots.

## Payment and background events

Use provider test fixtures. Check environment and account before creating test records. Validate event authenticity with the official library, record idempotency at the durable write, and test duplicate, delayed and out-of-order delivery. Confirm an interrupted retry leaves one intended transition. UI success alone cannot grant durable access. Separate sandbox evidence from live configuration and avoid real charges or external sends during testing.
