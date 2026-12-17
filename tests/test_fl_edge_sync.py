"""End-to-end tests for School-in-a-Box SQLite -> EdgeWorker -> Coordinator sync."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tinsel_edu.concepts import Concept
from tinsel_edu.questions import Question
from tinsel_fl.coordinator_api import CoordinatorConfig, create_coordinator_app
from tinsel_fl.edge_worker import EdgeWorker
from tinsel_fl.federated import SchoolClient, federated_calibration
from tinsel_fl.privacy import PrivacyBudget
from tinsel_fl.simulation import SchoolSpec, SimulationConfig, simulate
from tinsel_fl.sqlite_source import load_school_data, seed_simulated_school_dbs


@pytest.fixture
def three_school_dbs(tmp_path: Path):
    concepts = [Concept("c1", "Whole numbers", "t1", "s1")]
    questions = [
        Question(f"q{i}", "c1", f"Question {i}", 0.1 + 0.08 * i, "short_answer", "1")
        for i in range(10)
    ]
    config = SimulationConfig(
        schools=(
            SchoolSpec("school-a", 20, -0.3),
            SchoolSpec("school-b", 35, 0.1),
            SchoolSpec("school-c", 50, 0.4),
        ),
        answers_per_learner=8,
        seed=123,
    )
    world = simulate(concepts, questions, config)
    db_dir = tmp_path / "institutions"
    seed_simulated_school_dbs(world, db_dir)
    return world, db_dir, ["school_a", "school_b", "school_c"]


def test_edge_sync_matches_in_memory_federated_calibration(three_school_dbs):
    world, db_dir, school_ids = three_school_dbs
    snapshots = [load_school_data(sid, db_dir) for sid in school_ids]

    expected = federated_calibration(
        [SchoolClient(s.institution_id, s.responses) for s in snapshots],
        world.authored_difficulty,
        min_answers=5,
        max_rounds=25,
    )

    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=len(school_ids),
            min_answers=5,
            max_rounds=25,
            token="secret-token",
        )
    )
    http = TestClient(app)

    workers = [
        EdgeWorker(
            snapshot=snap,
            coordinator_url="http://testserver",
            token="secret-token",
            http_client=http,
        )
        for snap in snapshots
    ]

    while not workers[0].fetch_round()["done"]:
        for worker in workers:
            worker.sync_round()

    final = http.get(
        "/fl/v1/difficulties", headers={"Authorization": "Bearer secret-token"}
    ).json()

    assert final["rounds_completed"] == expected.rounds
    assert set(final["difficulties"]) == set(expected.difficulties)
    for qid, diff in expected.difficulties.items():
        assert final["difficulties"][qid] == pytest.approx(diff, abs=1e-6)


def test_edge_sync_with_formal_dp_exports_fallback_and_never_sends_raw_ids(
    three_school_dbs, tmp_path: Path
):
    world, db_dir, school_ids = three_school_dbs
    snapshots = [load_school_data(sid, db_dir) for sid in school_ids]

    budget = PrivacyBudget(epsilon=4.0, delta=1e-5, unit="record")
    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=len(school_ids),
            min_answers=5,
            max_rounds=8,
            privacy_budget=budget,
        )
    )

    # Intercept every POST body to verify no raw learner IDs ever cross the wire.
    sent_payloads: list[dict] = []
    http = TestClient(app)
    original_post = http.post

    def spying_post(url, *args, **kwargs):
        if "json" in kwargs:
            sent_payloads.append(kwargs["json"])
        return original_post(url, *args, **kwargs)

    http.post = spying_post  # type: ignore[method-assign]

    workers = [
        EdgeWorker(
            snapshot=snap,
            coordinator_url="http://testserver",
            seed=idx + 1,
            http_client=http,
        )
        for idx, snap in enumerate(snapshots)
    ]

    while not workers[0].fetch_round()["done"]:
        for worker in workers:
            worker.sync_round()

    assert sent_payloads
    raw_wire = json.dumps(sent_payloads)
    assert "learner-" not in raw_wire
    assert "submitted_answer" not in raw_wire

    out_file = tmp_path / "edge" / "school_a_calibrated.json"
    exported = workers[0].export_calibrated(out_file, local_fallback=True)
    assert out_file.exists()
    assert exported["privacy"] is not None
    assert exported["privacy"]["epsilon"] <= budget.epsilon + 1e-12
    assert set(exported["difficulties"]) == set(world.authored_difficulty)


def test_coordinator_rejects_bad_token_and_extra_fields(three_school_dbs):
    world, _, _ = three_school_dbs
    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=1,
            token="top-secret",
        )
    )
    http = TestClient(app)

    assert http.get("/fl/v1/round").status_code == 401
    assert (
        http.get("/fl/v1/round", headers={"Authorization": "Bearer wrong"}).status_code
        == 401
    )

    # Extra raw fields must be rejected by strict Pydantic schema (422).
    bad_payload = {
        "school_id": "school_a",
        "round_id": 1,
        "statistics": {},
        "raw_learner_ids": ["learner-1"],
    }
    resp = http.post(
        "/fl/v1/updates",
        json=bad_payload,
        headers={"Authorization": "Bearer top-secret"},
    )
    assert resp.status_code == 422

    # NaN / Inf floats must be rejected (422).
    nan_resp = http.post(
        "/fl/v1/updates",
        content=(
            '{"school_id":"school_a","round_id":1,'
            '"statistics":{"q0":{"gradient":NaN,"curvature":1.0,"answers":10}}}'
        ),
        headers={
            "Authorization": "Bearer top-secret",
            "Content-Type": "application/json",
        },
    )
    assert nan_resp.status_code == 422

    # Below min_answers must be rejected (400).
    low_resp = http.post(
        "/fl/v1/updates",
        json={
            "school_id": "school_a",
            "round_id": 1,
            "statistics": {"q0": {"gradient": 0.1, "curvature": 0.2, "answers": 2}},
        },
        headers={"Authorization": "Bearer top-secret"},
    )
    assert low_resp.status_code == 400

    # Duplicate submission in the same round must be rejected (409).
    app2 = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=2,
            min_answers=5,
        )
    )
    http2 = TestClient(app2)
    valid = {
        "school_id": "school_a",
        "round_id": 1,
        "statistics": {"q0": {"gradient": 0.1, "curvature": 0.2, "answers": 5}},
    }
    assert http2.post("/fl/v1/updates", json=valid).status_code == 200
    assert http2.post("/fl/v1/updates", json=valid).status_code == 409
