# Build status

Authoritative source: attached nine-page RetainIQ Master Build Plan, fully read; extracted verbatim in docs/authoritative_specification.txt.

## Phase 1 — in progress
- Empty workspace inspected; source PDF preserved.
- Python 3.11 isolated environment provisioned; pinned dependency resolution underway.
- Default full (50,000 customers) and smoke (1,500) configurations created.
- Local execution uses SQLite with enforced foreign keys when PostgreSQL/Docker are absent; PostgreSQL 16 remains the Compose deployment target. Both use identical portable SQL marts.
- Monetary fields use integer paise; dates represent UTC calendar dates. Decision snapshots are UTC end-of-day.

## Engineering decisions
- No paid services or external data. Every result will be labeled synthetic.
- Historical monthly features use only information available at snapshot; future outcomes and simulator oracle data are isolated.
- Campaigns are randomized in alternate months to preclude overlapping 30-day assignments.
- Conditional value starts after the initial 30-day retention decision; first-period survival is not multiplied into uplift value again.
- Current workspace is the requested source destination; final portable archive will also be saved for handoff.

## Phases 1–5 — implemented and smoke-executed
- Installed Python 3.11.18 and all dependencies from fully resolved requirements.txt.
- Smoke: 1,500 identities; 15,169 invoices/usage rows; 4,617 mature randomized assignments.
- Fixed a February 30-day boundary defect caught by outcome consistency validation; rerun shows zero mismatches, overlapping experiments or reactivation errors.
- All six SQL marts built; monthly MRR bridge residual is exactly zero.
- Churn baselines/challenger, separate calibration/selection, disjoint sensitivity, SHAP, hazards, uplift, finance, CP-SAT and greedy fallback implemented.
- CLI score/optimize/evaluate/export all smoke-executed successfully. Seven initial unit tests passed.

## Phase 6 — implemented, integration verification underway
- Six functional Streamlit pages, scoped filters, empty states, real optimizer action, CSV exports, experiment calculator and FastAPI routes.
- Docker Compose targets PostgreSQL 16; CI includes a real PostgreSQL smoke pipeline.
- Full 50,000-customer demo and expanded integration tests launched.

## Additional decisions
- Local UTC dates use ISO date strings for portable SQL; 30/60/90 usage names mean calendar-month aggregates, documented explicitly.
- February calibration is separate from March–April validation selection. Test is never used for tuning.
- Historical downgrade offers are synthetic retention-response surrogates, not observed 12-month plan economics. Offline profit is explicitly a contribution proxy.
- Cohort/funnel channel and segment filters apply; plan filter is excluded there to avoid survivor/current-plan conditioning. Fixed test evidence is labeled independent of global display filters.
- Review corrected held-out policy sampling to each customer's **first** test assignment. Choosing the last would condition inclusion on future survival and could bias randomization. This choice is independent of subsequent outcomes.

## Final execution results — complete implementation

### Full data and models
- Full fixed-end run completed: 50,000 identities; 525,190 invoices and usage aggregates; 55,540 subscription intervals; 60,863 tickets; 32,992 cancellations; 158,239 mature randomized assignments.
- 17,008 active customers at 2026-12-31. All 36 MRR bridges reconcile to zero paise. No FK/null/key constraint failures, subscription overlap, reactivation, immature assignments, overlapping experiments or outcome inconsistencies. Assignment-balance chi-square p = 0.4753.
- LightGBM selected on held-out validation. Untouched test: 66,034 untreated customer-months, PR-AUC 0.179293, ROC-AUC 0.671826, Brier 0.0639955, top-decile lift 2.79790. Customer-disjoint sensitivity: PR-AUC 0.176178, lift 2.76027.
- Full allocation: 1,279 selected; reserved 49,997,860 paise (₹499,978.60) of 50,000,000; expected spend 47,122,912 paise; modeled incremental contribution 177,074,112 paise (₹1,770,741.12); expected incremental retained 118.255; support 172/300, onboarding 500/500. CP-SAT FEASIBLE, relative objective gap 0.03153. Not proven optimal.
- Held-out policy sample was corrected to the first randomized assignment per identity and evaluation/export rerun. Optimized IPW incremental contribution proxy: −₹51.52/customer, bootstrap 95% interval [−₹367.24, ₹274.29]; ESS 3,047. This is inconclusive, not verified financial improvement. Memo and case study explicitly recommend a real randomized pilot before rollout.
- First complete full execution took about 231 seconds; subsequent corrected evaluation 27.36 seconds and final report export about 11.37 seconds. Current per-phase timings are in artifacts/full/timings.json. Generation/training had no resource blocker.

### Executed verification
- `.venv/bin/python -m pytest -q`: **16 passed** in 10.74 seconds. Remaining warnings are dependency deprecation/feature-name/SHAP compatibility notices, not failed assertions.
- `.venv/bin/ruff check src app tests scripts`: **all checks passed**.
- Fresh isolated smoke pipeline runs inside integration tests. Seeded duplicate generation has identical dataset hash.
- All six Streamlit pages and the live optimizer button pass both smoke and full-artifact AppTest execution. Empty selections handled on every page.
- API valid/invalid dates, inputs, missing IDs, missing artifacts, empty scope, zero budget and paginated results pass. Pagination caches each solved scenario (last eight) to prevent separate-page reoptimization.
- Actual uvicorn and Streamlit subprocess startup checks return HTTP 200; API artifact_ready=true.
- PostgreSQL **16.2** provisioned using a temporary pgserver binary distribution. Initial Unix socket attempt was unavailable in the environment; standard local TCP startup worked. **All eight smoke phases ran successfully on PostgreSQL** in 8.51 seconds. Provisioning package is verification tooling, not an application dependency. Docker deployment targets PostgreSQL 16.

### Commands executed
```bash
uv venv --python 3.11 .venv
uv pip compile requirements.in -o requirements.txt
uv pip install --python .venv/bin/python -r requirements.txt
uv pip install --python .venv/bin/python --no-deps -e .
.venv/bin/python -m retainiq.cli demo --config config/default.yaml
.venv/bin/python -m retainiq.cli evaluate --config config/default.yaml
.venv/bin/python -m retainiq.cli export --config config/default.yaml
.venv/bin/python -m pytest -q
.venv/bin/ruff check src app tests scripts
RETAINIQ_CONFIG=config/default.yaml .venv/bin/python scripts/verify_full_ui.py
.venv/bin/python scripts/verify_services.py
# With a dedicated PostgreSQL 16 database running:
DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/postgres .venv/bin/python scripts/verify_postgres.py
```

### Deliverables and remaining verification limits
- Source code, configuration, complete pipeline, trained full artifacts, six-page app, API, unit/integration tests, CI, container definitions, exports, SQL, methodology, dictionaries, model card, experiment plan, Power BI guide, executive memo, case study, three verified resume templates and demo script are present.
- `docs/verified_results/` is a small source-friendly snapshot of executed evidence. Full bulk data remain in ignored `artifacts/full/`.
- Docker daemon/Compose are unavailable here: Compose startup was not executed. Run `docker compose up --build` on a Docker-capable machine.
- Screenshot attempt found a Chromium launcher without its binary; Playwright download was denied HTTP 403. Functional UI execution passed, but browser visual review is unverified. Follow docs/screenshots/README.md to capture actual pages; no fake screenshots or PBIX were created.
- No mandatory business module is unfinished. Outstanding steps are Docker lifecycle verification and screenshot/visual review. This is a local synthetic demonstration, not production or real-world causal validation.

### Portable checkpoint
The handoff archive includes all source, documentation, verified full-run evidence, and complete smoke artifacts. From the extracted root, install requirements and use `RETAINIQ_CONFIG=config/smoke.yaml` to open the checkpoint immediately. To reproduce the full dataset, run `python -m retainiq.cli demo --config config/default.yaml`. All full artifacts are also preserved in the current workspace.

## GitHub publication preparation
- Prepared a source-only main branch for the requested new repository under nbhatia1710.
- Excluded local environments, .env files, Streamlit secrets, private keys, local tool state, generated datasets, database/model binaries and archives.
- Reviewed 92 staged files; targeted credential/private-key scan found no matches. Retained only explicit local-demo credentials in sample/deployment configuration.
- Normalized local workspace paths in published evidence; original config hash remains labeled as the original execution configuration.
- Repository creation/upload requires authenticated GitHub access; no remote repository has been created yet.
