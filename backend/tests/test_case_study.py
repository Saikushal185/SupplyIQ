from datetime import datetime, date
import pytest
from backend.ml.case_study import project, summarize
from backend.ml.predict import _coerce_date


def test_origin_rejects_future_observation():
    with pytest.raises(ValueError):
        project({"item": [1] * 361}, 1860)


def test_zero_denominator_preserves_error():
    metrics = summarize([dict(actual=0, seasonal=0, prophet=1, hybrid=2)])
    assert metrics["hybrid"] == {"mae": 2, "wape": None}
    assert _coerce_date(datetime(2020, 1, 2)) == date(2020, 1, 2)


def test_incident_uses_only_previous_arrivals():
    from backend.ml.case_study import incident_events

    rows = [dict(day=d, actual=5, hybrid=5, seasonal=4) for d in range(4)]
    events = list(incident_events(rows))
    assert [event["fallback"] for event in events] == [False, False, False, True]
    assert [event["alert"] for event in events] == [False, False, True, True]
    assert events[-1]["issued"] == 4 and events[-1]["error"] == 1
