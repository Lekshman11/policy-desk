# PolicyDesk – 26-Day Work Log

## Day 1 – Work Done
- Created the Python virtual environment (`.venv`) and installed project dependencies.
- Seeded the demo data (5 demo users and 8 policy documents).
- Trained and promoted the ticket triage model.
- Installed frontend packages and built the web app (`web/dist/`).
- Started the PolicyDesk app and verified the question *"What is the limit for vendor payments?"* for both `asha@acme.example` (`not_found`, no finance access) and `farid@acme.example` (`answered` with citation from *Vendor Payment Controls*).
- Ran and passed all tests (`136 passed`), linting, type checks, evaluation gate, traceability, secret scan, and UI checks.
- Initialized Git, created the `policydesk` GitHub repository, committed (`Day 1`), and pushed to `main`.

## Day 2 – Work Done
- Rewrote `docs/MRD.md` in plain English covering problem, target users, alternatives, intent, success measures, stop conditions, failure risks, and interview questions, with every number explicitly marked as `MEASURED` or `ASSUMED`.
- Updated `AGENTS.md` by adding a new Design rule requiring automated tenant/department isolation tests for any new endpoint or query, while keeping all Security rules intact.
- Performed the "Break it on purpose" comparison (vague praise vs. 5 failure reasons with cheap tests) and ran all repository verification checks.

## Day 3 – Work Done
- Reviewed `docs/MRD.md` and `docs/PRD.md` without modifying any code.
- Rewrote the Main user story and two functional requirements (`FR-01` and `FR-03`) in `docs/PRD.md` in plain words while preserving all requirement IDs.
- Audited all 15 functional requirements (`FR-01`–`FR-15`) for testability, expected inputs/outputs, and missing negative test cases (wrong user, repeat request, service down).
- Ran `python -m scripts.trace_matrix` (`57 requirements, 50 with automated tests, 7 proven another way`, `missing tests: none`).
- Executed the "Break it on purpose" check by temporarily adding `FR-16` to `docs/PRD.md`, confirming `trace_matrix` exited with code `1` (`missing tests: FR-16`), and removing `FR-16` afterward.
- Implemented 14 new negative tests across `tests/` covering wrong-user/tenant isolation, repeat requests, and service-down fallbacks across `FR-01`–`FR-15`.

## Day 4 – Work Done
- Completed Lab 4 by removing `app/capacity.py`, rebuilding `Load`, `estimate()`, and `price_per_user()` from `tests/test_capacity.py` with formula comments and Little's law, and passing `scripts.lab check 4` (`3 passed`).
- Ran `scripts.capacity` across the base case (`10,000` users, `$645/mo`), short context + `30%` cache (`$135.45/mo`), and the `100,000`-user scale/break-it drill (`$6,450/mo`, `41.67` in-flight calls).
- Updated the fixed monthly cost assumption in `scripts/pricing.py` (`$250/month`) and ran `scripts.pricing` for `70%` gross margin unit economics.
- Ran and passed all lint, type, evaluation, traceability, secret-scan, and `pytest` checks (`150 passed`).

## Day 5 – Work Done
- Read `docs/architecture.md` and all seven records in `docs/adr/` (`0001`–`0007`).
- Authored ADR 8 in `docs/adr/0008-shared-db-with-tenant-isolation.md` covering shared database with `tenant_id` isolation vs. database-per-customer.
- Completed the C4 diagram review, the three-architecture proposal for `docs/PRD.md`, the exam results portal drill, and the "Break it on purpose" on-premise data constraint analysis.
- Ran and passed all verification checks (`ruff`, `mypy`, `pytest`, `evaluate`, `trace_matrix`, `secret_scan`).

## Day 6 – Work Done
- Completed Lab 6 by removing `app/config.py` and `app/ports.py`, rebuilding `Settings`/`load_settings()` and the `ChatModel`/`Embedder` `Protocol` interfaces, and passing `scripts.lab check 6` (`4 passed`).
- Compared our rebuilt files against the reference (`scripts.lab compare 6`) and verified production refuses weak/missing `SECRET_KEY` and real providers refuse missing `LLM_API_KEY`.
- Performed the "Break it on purpose" check (`if False:` on the prod secret check -> `1 failed, 3 passed`, failing `test_production_refuses_a_weak_secret`) and restored the check afterward.
- Ran and passed all lint, type, evaluation, traceability, secret-scan, and `pytest` checks (`150 passed`).

## Day 7 – Work Done
- Completed Lab 7 by removing `app/db.py` and `app/repo.py`, rebuilding `Database` (short transactions with `BEGIN IMMEDIATE`, WAL mode, repeatable migrations) and repository queries (`?` bindings, `tenant_id` + department filtering, SHA-256 audit chain), and passing `scripts.lab check 7` (`5 passed`).
- Compared our rebuilt files against the reference (`scripts.lab compare 7`) and audited all `.execute(` SQL queries across `app/` and `app/api/` for `tenant_id` isolation.
- Checked for `psql`/`docker` (not installed on this machine) and reviewed `db/postgres/schema_rls.sql` + `db/postgres/rls_test.sql`.
- Ran and passed all lint, type, evaluation, traceability, secret-scan, and `pytest` checks (`150 passed`).

## Day 8 – Work Done
- Completed Lab 8 by removing `app/security.py`, rebuilding password hashing (`hashlib.scrypt` with random 16-byte salt and `hmac.compare_digest`), account lockout (5 failures -> 15-minute lock with `LOGIN_FAILED` for all failure modes and dummy hash timing protection), HS256 JWT session tokens (`issue_token` / `user_from_token` re-reading the user from the DB), and `require_role()`, and passing `scripts.lab check 8` (`5 passed`).
- Compared our rebuilt `app/security.py` against the reference (`scripts.lab compare 8`).
- Executed the "Break it on purpose" check (`if correct:` instead of `if correct and not locked:` -> `1 failed, 4 passed`, failing `test_account_locks_after_five_failures_then_opens`) and restored the lockout check afterward.
- Ran and passed all lint, type, traceability, secret-scan, and `pytest` checks (`150 passed`).

## Day 9 – Work Done
- Completed Lab 9 by removing `app/chunking.py` and `app/ingest.py`, rebuilding `split_sections()`, `split_words()` (`120`-word windows with `20`-word overlap), `chunk_document()`, `parse_front_matter()`, and idempotent `ingest_document()` (SHA-256 content hash check, embedding outside the write transaction, transactional chunk replacement with `ON DELETE CASCADE`, and audit logging), and passing `scripts.lab check 9` (`7 passed`).
- Compared our rebuilt files against the reference (`scripts.lab compare 9`).
- Added a policy document (`data/docs/acme/remote-work-policy.md`), ran `scripts.seed` twice (`Added 0 users and saved 1 documents.` on first run, `Added 0 users and saved 0 documents.` on second run), and removed the extra file afterward so the 8-document test suite stays green.
- Executed the "Break it on purpose" check (`if False:` on the content-hash check -> `1 failed, 6 passed`, failing `test_saving_twice_changes_nothing`) and restored the check afterward.
- Ran and passed all lint, type, traceability, secret-scan, and `pytest` checks (`150 passed`).
