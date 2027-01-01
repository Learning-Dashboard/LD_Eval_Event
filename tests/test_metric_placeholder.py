import json
from pathlib import Path

import pytest

from logic.metrics_logic import metric_recalculation
from logic.metrics_logic.metric_placeholder import load_query_template


@pytest.fixture
def template(tmp_path):
    path = tmp_path / "metric.query"
    path.write_text(
        json.dumps(
            [
                {"$match": {"assigned_to": "$$studentUser"}},
                {"$project": {"limit": "{{threshold}}", "field": ["hours_", "$$studentUser"]}},
            ]
        )
    )
    return path


def test_values_cannot_add_stages_or_operators(template):
    name = 'x"}}, {"$out": "metrics.Other"}, {"$match": {"a": "b'

    pipeline = load_query_template(template, {"$$studentUser": name, "{{threshold}}": 25})

    assert pipeline == [
        {"$match": {"assigned_to": name}},
        {"$project": {"limit": 25, "field": ["hours_", name]}},
    ]


def test_every_quality_model_query_is_valid_json():
    queries = list(Path("QUALITY_MODELS").rglob("*.query"))

    assert queries
    for query in queries:
        assert isinstance(load_query_template(query), list)


def test_student_name_that_mongodb_would_read_as_a_field_is_skipped(monkeypatch):
    def fail(*_args, **_kwargs):
        raise AssertionError("MongoDB must not be queried")

    monkeypatch.setattr(metric_recalculation, "run_mongo_query_for_metric", fail)
    monkeypatch.setattr(metric_recalculation, "store_metric_result", fail)

    metric_recalculation.compute_metric_for_student({}, "push", "$user.login", "Team1")
