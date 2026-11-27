"""Reproducible M5 evaluation using the production model and feature functions."""

import argparse
import csv
import json
from datetime import date, timedelta
from io import TextIOWrapper
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

from backend.ml import predict, train

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "frontend/public/backtest.json"
ORIGINS = (1860, 1867, 1874)


def read_slice(archive):
    candidates = []
    with ZipFile(archive) as z, z.open("sales_train_validation.csv") as raw:
        for row in csv.DictReader(TextIOWrapper(raw, encoding="utf8")):
            if row["store_id"] != "CA_1":
                continue
            training = [row[f"d_{day}"] for day in range(1501, 1861)]
            if (
                any(not n.isdigit() for n in training)
                or sum(int(n) > 0 for n in training) < 10
            ):
                continue
            candidates.append((sum(map(int, training)), row["item_id"], row))
    if len(candidates) < 2:
        raise ValueError("Need at least two eligible items")
    candidates.sort(key=lambda x: (x[0], x[1]))
    chosen = [
        candidates[0],
        min((c for c in candidates if c[0] == candidates[-1][0]), key=lambda c: c[1]),
    ]
    output = {}
    for _, item, row in chosen:
        series = [row[f"d_{day}"] for day in range(1501, 1882)]
        if any(not n.isdigit() for n in series):
            raise ValueError("Missing or invalid observation for selected item")
        output[item] = list(map(int, series))
    return output


def project(history, origin):
    feature_rows, fitted, predictions, scopes = [], [], {}, {}
    for item, series in history.items():
        if len(series) != origin - 1500:
            raise ValueError("History must end at the declared origin")
        obs = [
            predict.SalesObservation(
                date(2011, 1, 29) + timedelta(days=1500 + i),
                v,
                None,
                None,
                item,
                "CA_1",
            )
            for i, v in enumerate(series)
        ]
        features = predict.engineer_history_features(obs)
        model, fitted_values = train._fit_prophet(features)
        if isinstance(model, predict.SeasonalBaselineModel):
            raise RuntimeError("Prophet failed to fit; model comparison cannot proceed")
        feature_rows.extend(features)
        fitted.extend(fitted_values)
        scopes[item] = (features, predict._forecast_prophet_baseline(model))
    correction, _ = train._fit_xgb_residual_model(feature_rows, fitted)
    for item, (features, forecast) in scopes.items():
        hybrid, _ = predict.forecast_from_history(features, forecast, correction)
        predictions[item] = {
            "seasonal": history[item][-7:],
            "prophet": [max(0, round(r["yhat"])) for r in forecast],
            "hybrid": [r["predicted_units"] for r in hybrid],
        }
    return predictions


def summarize(rows):
    out = {}
    for model in ("seasonal", "prophet", "hybrid"):
        errors = [abs(r[model] - r["actual"]) for r in rows]
        demand = sum(r["actual"] for r in rows)
        out[model] = {
            "wape": sum(errors) / demand if demand else None,
            "mae": mean(errors),
        }
    return out


def inventory(rows, initial, model):
    units = initial
    stockouts = arriving = 0
    closing = []
    for i, r in enumerate(rows):
        units += arriving
        arriving = 0
        if i % 7 == 0:
            arriving = max(0, sum(x[model] for x in rows[i : i + 7]) - units)
        stockouts += r["actual"] > units
        units = max(0, units - r["actual"])
        closing.append(units)
    return dict(
        stockout_days=stockouts,
        average_inventory=mean(closing),
        holding_cost=0.05 * sum(closing),
    )


def backtest(archive):
    series = read_slice(archive)
    rows = []
    for origin in ORIGINS:
        end = origin - 1500
        forecasts = project({item: v[:end] for item, v in series.items()}, origin)
        for item, models in forecasts.items():
            for i in range(7):
                rows.append(
                    dict(
                        item=item,
                        origin=origin,
                        day=origin + 1 + i,
                        actual=series[item][end + i],
                        **{m: v[i] for m, v in models.items()},
                    )
                )
    report = {"summary": summarize(rows), "items": {}, "rows": rows}
    for item, values in series.items():
        subset = [r for r in rows if r["item"] == item]
        report["items"][item] = {
            "incident": list(incident_events(subset)),
            "training_mean": mean(values[:360]),
            "history": values[346:360],
            "metrics": summarize(subset),
            "simulation": {
                m: inventory(subset, sum(values[353:360]), m) for m in report["summary"]
            },
        }
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2))
    print(json.dumps(report["summary"], indent=2))


def incident_events(rows):
    """Issue first, then observe the actual and update the next decision."""
    streak = 0
    for row in rows:
        fallback = streak >= 3
        shadow = row["hybrid"] + 1000
        issued = row["seasonal"] if fallback else shadow
        error = abs(issued - row["actual"])
        streak = streak + 1 if abs(shadow - row["actual"]) > 20 else 0
        yield dict(
            day=row["day"],
            issued=issued,
            actual=row["actual"],
            error=error,
            fallback=fallback,
            alert=streak >= 3,
        )


def replay(report):
    item = max(report["items"], key=lambda x: report["items"][x]["training_mean"])
    arrivals = (r for r in report["rows"] if r["item"] == item)
    for event in incident_events(arrivals):
        source = (
            "seasonal fallback"
            if event["fallback"]
            else "induced +1000 hybrid incident"
        )
        print(
            f"d_{event['day']} issued {event['issued']} ({source}); actual arrived {event['actual']}; absolute error {event['error']}"
        )
        if event["alert"] and not event["fallback"]:
            print(
                "ALERT: three consecutive shadow errors above 20 units. Next issue uses the seasonal baseline."
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["backtest", "replay"])
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    if args.action == "backtest":
        if not args.archive:
            parser.error("Provide the downloaded m5.zip")
        backtest(args.archive)
    else:
        replay(json.loads(REPORT.read_text()))
