# Forecast serving decision

Use the same-weekday-last-week forecast on this slice. The comparison covers two volume extremes in CA_1, 21 days each and three non-overlapping forecast weeks. Model selection, training boundaries and replenishment assumptions are in [the slice plan](CASE_PLAN.md). The backtest uses the same feature engineering, Prophet fit, global residual fit and forecast composition as the service. At each issue date it passes only the prefix ending at that origin. Residual labels use Prophet fitted values within that prefix. Future lag features use predicted values. Missing observations invalidate the chosen slice; zero sales are observed data. This offline replay bypasses PostgreSQL, Redis and email.

| Model | Overall WAPE | Fast item MAE | Slow item MAE | Fast item simulated stockout days / mean inventory |
|---|---:|---:|---:|---:|
| Same weekday last week | 29.38% | 14.76 | 0.00 | 2 / 131.00 |
| Prophet | 50.33% | 25.29 | 0.00 | 0 / 259.71 |
| Prophet + XGBoost | 56.02% | 27.86 | 0.29 | 0 / 272.00 |

Fast item FOODS_3_090 and intermittent HOUSEHOLD_2_202. WAPE is summed absolute error divided by summed units. The slow item sold zero units in the test weeks, so its individual WAPE is undefined. Its simulated average inventory was 0, 0 and 2.52 units under the three models, with zero stockout days each. The hybrid's larger inventory reduced simulated fast-item stockouts but raised holding cost from $137.55 to $285.60. Lost-sale margin is unknown, so this comparison cannot settle the economic optimum. Historical stockouts may censor observed sales.

The monitoring replay injects a +1,000-unit error into shadow hybrid forecasts. On day 1863, the third observed absolute error above 20 triggers an alert. Day 1864 issues the seasonal 61 units against 47 actual. The threshold is illustrative. The chart preserves the original predictions. This exercise verifies replay behavior only.

## Research and review

- [Nixtla M5 loader](https://github.com/Nixtla/datasetsforecast/blob/main/datasetsforecast/m5.py), reference for retrieving the public competition files and identifying the validation split. The ingestion reads selected members of the archive; no package installation required.
- [Prophet diagnostics](https://github.com/meta/prophet/blob/main/docs/_docs/diagnostics.md), reference for cutoff and horizon semantics. Explicit shared rolling cutoffs allow the same test weeks for all three models.
- Real-model testing exposed a pandas Timestamp passing as a plain date and a CmdStanPy version incompatibility. The inference fix normalizes datetime subclasses; the environment pins the tested backend. The backtest raises if Prophet silently substitutes the fallback. Artifact reads require the trusted local artifact directory. Joblib remains a trusted-input format. Public API scope identifiers are UUID-validated. Existing API and cache tests ran with controlled dependencies.

## Interview walkthrough

I tested whether the cost of serving the hybrid was justified. I selected volume extremes using the first 360 days and refit all models at the same three origins. The seasonal baseline won on forecast error. The slow seller illustrates why WAPE alone is inadequate: its 21 test days summed to zero. Inventory simulation then showed a real trade-off in the assumptions: the hybrid avoided two simulated stockout days by carrying more than twice as much inventory on average. I would serve the baseline for these items and evaluate stockout cost and more stores before expanding that conclusion.

## Resume

- Backtested three seven-day forecasting methods over 42 item-day outcomes from real M5 sales, measuring 29.38% WAPE for seasonal repeat versus 56.02% for the Prophet/XGBoost hybrid.
- Replayed a deliberately degraded forecast stream and verified next-issue fallback after three consecutive errors, while quantifying simulated stockout and inventory trade-offs.


## Design and review record

The installed registry and GitHub were searched for unlsop, Unslop and Better UI. The original spelling yielded no matching repository. Unslop also refers to prose-cleaning tools and a profile generator. Better UI has upstream and vendored copies. Used the instructions directly from Damir Sokolovsky's UI-specific [Unslop skill](https://github.com/heydamir/unslop/blob/main/skills/unslop/SKILL.md) and Jakub Krehel's [Better UI skill](https://github.com/jakubkrehel/skills/blob/main/skills/better-ui/SKILL.md). Both are installable agent skills; neither required running an installer here.

Browser checks used Edge at 1366 × 950 and 390 × 844. The final captured states fit the viewport width. Tab traversal was exercised, and axe-core's text color-contrast rule reported zero violations on those states. Canvas chart labels were inspected visually; axe does not certify those labels. These checks cover the default theme. Screenshots are in reports/desktop.png and reports/mobile.png.

**CodeRabbit review pending.** Free hosted review of the unpublished diffs was authorized. Neither CodeRabbit CLI nor its VS Code extension was installed, and winget returned no package. Automatic approval review rejected the command to download the official Windows PowerShell installer for inspection with the reason “blocked by policy.” No project diff was submitted and there are no CodeRabbit findings. Local test, browser and manual findings are identified separately. [Official Windows installation and authentication](https://docs.coderabbit.ai/cli/windows).

The Forecast Studio link opens the historical comparison even when the live backend is unavailable. Tested that error path, item selector focus, three successive actual arrivals, warning text and next-issue fallback. Chart completion was checked by waiting for the canvas. Actuals, hybrid and previous-week sales use labeled series and the baseline uses a dashed line. The demo ships a populated report, so there is no empty-query state. Catching malformed Redis JSON as a cache miss was a manual-review fix with a regression test. The backend suite passed 34 tests, and frontend TypeScript checking passed. Docker was absent; the live PostgreSQL/Redis stack was not started. Forecast math was exercised through the same inference function as the serving endpoint, with API persistence covered by controlled tests.

## Verified change scope

Base commit `4858bf5d52f4e1048c138345b7dd50f31af36ac7`. Local commands exercised: `python -m backend.ml.case_study backtest <downloaded m5.zip>; python -m backend.ml.case_study replay; python -m pytest backend/tests -q; npm ci; Next.js dev server; tsc --noEmit`.

- `.gitignore`
- `CASE_PLAN.md`
- `HANDOFF.md`
- `README.md`
- `backend/ml/case_study.py`
- `backend/ml/predict.py`
- `backend/requirements.txt`
- `backend/services/cache_service.py`
- `backend/tests/test_case_study.py`
- `backend/tests/test_runtime_fallbacks.py`
- `frontend/app/forecast/evaluation/page.tsx`
- `frontend/app/forecast/page.tsx`
- `frontend/public/backtest.json`
- `reports/desktop.png`
- `reports/mobile.png`
