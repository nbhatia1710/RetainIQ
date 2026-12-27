# RetainIQ

**Customer retention and revenue intelligence for a fictional Indian SaaS business. All data and results are synthetic.**

RetainIQ answers **who to retain, which action to offer, how much to reserve, and what incremental contribution to expect**. It combines a reproducible relational pipeline, SQL analytics, calibrated churn scoring, contribution-based customer value, randomized-treatment uplift, constrained multi-action allocation and held-out policy evaluation. Six interactive Streamlit pages and a typed FastAPI expose computed artifacts.

## Run locally

Python **3.11** recommended. No external dataset, credentials or paid service is needed. Run commands from the repository root.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
python -m retainiq.cli demo --config config/smoke.yaml
export RETAINIQ_CONFIG=config/smoke.yaml
python -m streamlit run app/Home.py
```

Open http://localhost:8501. In a second activated terminal with the same `RETAINIQ_CONFIG`:

```bash
python -m uvicorn retainiq.api.main:app --host 127.0.0.1 --port 8000
```

Open http://localhost:8000/docs. `/health` reports artifact readiness. The UI handles missing artifacts with the exact pipeline command.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
python -m retainiq.cli demo --config config/smoke.yaml
$env:RETAINIQ_CONFIG="config/smoke.yaml"
python -m streamlit run app/Home.py
# Second activated terminal, with the same environment variable:
python -m uvicorn retainiq.api.main:app --host 127.0.0.1 --port 8000
```

If activation is restricted, invoke `.venv\Scripts\python.exe` directly. On Linux, LightGBM may require the OS `libgomp1` package; Docker includes it.

### Full 50,000-customer build

```bash
python -m retainiq.cli demo --config config/default.yaml
export RETAINIQ_CONFIG=config/default.yaml
python -m streamlit run app/Home.py
```

Full configuration is the application's default. `make demo` runs smoke; `make full` runs full. Activate the environment first, or use `make demo PYTHON=.venv/bin/python`. The executed full build took approximately four minutes on this workspace; hardware and solver time limits affect runtime. Generated outputs are in `artifacts/full/` or `artifacts/smoke/` and ignored by Git.

### Individual phases

```bash
python -m retainiq.cli generate --config config/smoke.yaml
python -m retainiq.cli load --config config/smoke.yaml
python -m retainiq.cli build-marts --config config/smoke.yaml
python -m retainiq.cli train --config config/smoke.yaml
python -m retainiq.cli score --config config/smoke.yaml
python -m retainiq.cli optimize --config config/smoke.yaml
python -m retainiq.cli evaluate --config config/smoke.yaml
python -m retainiq.cli export --config config/smoke.yaml
```

`load` rebuilds the configured RetainIQ tables; use a dedicated database. `demo` executes all phases in order. Config centralizes fixed dates, seed, prices, margins, costs, capacities, split dates and paths. Dataset/config hashes, run ID, code revision, ordered features, metrics and timings are persisted. Dependencies are fully resolved and pinned in `requirements.txt`; direct dependencies are in `requirements.in`. Once installed, the demo needs no network.

## PostgreSQL 16 and Docker

Local SQLite fallback enforces keys and uses the same portable SQL. PostgreSQL 16.2 was separately provisioned and the smoke data load and all SQL marts were executed successfully. Docker is not installed in this execution environment, so the Compose lifecycle itself remains unexecuted here.

```bash
cp .env.example .env
docker compose up --build
```

Startup order: PostgreSQL health check → one-shot full pipeline → API health check → dashboard. Ports bind to localhost: PostgreSQL 5432, API 8000, dashboard 8501. Persistent named volumes hold database and artifacts. Docker defaults are local demo credentials, never production secrets. Use `docker compose down` to stop, and `docker compose down -v` only when intentionally deleting generated data.

To use a separately installed PostgreSQL database:

```bash
export DATABASE_URL='postgresql+psycopg://retainiq:retainiq_local_demo@localhost:5432/retainiq'
python -m retainiq.cli demo --config config/smoke.yaml
```

PowerShell uses `$env:DATABASE_URL="..."`. PostgreSQL CI runs the smoke pipeline against a PostgreSQL 16 service.

## Product

| Page | Working functionality |
|---|---|
| Executive overview | Scoped MRR/ARR, logo churn, GRR/NRR, reconciled waterfall, revenue trend, risk exposure, generated memo |
| Customer analytics | Mature cohort heatmap, explicit activation funnel, six segment dimensions, sample sizes, period changes |
| Churn intelligence | Risk distribution, customer search, raw-model SHAP drivers, calibration and test diagnostics, drift |
| Revenue intelligence | Conditional contribution distribution, risk/value matrix, qualified expansion-opportunity export |
| Strategy simulator | Budget/capacity/cost/uplift/value controls, actual CP-SAT execution, solver status/gap, recommendations and CSV |
| Experimentation | ITT arm effects/intervals, Holm adjustment, six-policy IPW comparison, ESS, customer-bootstrap intervals, live sample-size calculator |

Global date/plan/channel/segment filters apply to the current customer scope. Cohort/funnel analyses intentionally use acquisition populations, exclude plan filtering, and label that scope. Frozen evaluation panels clearly identify their separate held-out population.

## Verified full-run results

- 50,000 generated identities; 17,008 active at December 2026 month-end.
- Selected churn model: LightGBM. Untouched test: **PR-AUC 0.1793**, **ROC-AUC 0.6718**, **Brier 0.0640**, **top-decile lift 2.80×** on 66,034 untreated customer-months.
- Customer-disjoint sensitivity: PR-AUC **0.1762**, top-decile lift **2.76×**.
- Initial full-run allocation: **1,279 customers**, **₹499,978.60 reserved** of ₹500,000, and **₹1,770,741.12 modeled incremental contribution**. Solver **FEASIBLE**, approximately **3.15% bound gap**; this is not proven optimal and not realized ROI. Wall-clock-limited solves may produce a different feasible result on rerun.
- Every monthly MRR bridge reconciles exactly. Tests verify constraints, maturity, leakage exclusions, financial arithmetic, API behavior and all pages.

Consult the generated `case_study.md`, `executive_memo.md`, `model_metrics.json`, `optimization.json`, `policy_evaluation.csv` and `timings.json` for the exact current run. The policy comparison may be inconclusive; neither a high modeled return nor a positive point estimate proves a real business benefit.

## Validation

```bash
make test
make lint
# Equivalent direct commands:
python -m pytest -q
python -m ruff check src app tests scripts
```

Tests generate a fresh isolated smoke dataset and run the entire pipeline; they never depend on a previously generated artifact. They exercise PK/FK constraints, exact small-instance optimization, negative/zero/empty cases, deterministic fallback, eligibility, cost accounting, exact outcome windows, purge gaps, oracle isolation, API validation, every Streamlit page and the actual scenario button. `.github/workflows/ci.yml` additionally runs PostgreSQL smoke.

## Architecture and files

Seeded simulator → enforced raw warehouse → six SQL marts → point-in-time features → frozen churn/uplift and conditional value → candidate economics → constrained allocation → held-out evaluation → exports, UI and API.

- `src/retainiq/`: data, analytics, features, models, finance, optimization, evaluation, API and CLI.
- `sql/`: schema and readable CTE/window-function marts.
- `app/`: six Streamlit pages and shared presentation helpers.
- `config/`: full and smoke defaults; `tests/`: unit and integration checks.
- `docs/`: methodology, dictionaries, model card, experiment design, API guide, Power BI guide, demo script, acceptance map and screenshot procedure.
- `artifacts/`: generated data, SQL exports, models, diagnostics, recommendations and result-derived portfolio documents.
- `BUILD_STATUS.md`: executed work, decisions, verification and remaining environment limits.

## Boundaries

Monthly aggregate usage approximates rolling 30/60/90-day windows. Historical intervention delivery is a surrogate; downgrade future margin and twelve-month policy contribution are modeled proxies, not observed accounting outcomes. Survival hazards are smoothed training-only plan/tenure estimates assumed constant. Bootstrap intervals omit model/CLV uncertainty and external validity. Model explanations and segment comparisons are associative. The first randomized test assignment per identity avoids outcome-dependent repeat sampling. Every output is labeled synthetic.

No PBIX or screenshots are fabricated. Power BI CSVs and build instructions are provided. Browser capture was attempted, but the installed Chromium launcher had no binary and browser download returned 403. Follow `docs/screenshots/README.md` on a normal development machine; all six pages were executed through Streamlit's test harness here.
