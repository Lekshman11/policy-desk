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
