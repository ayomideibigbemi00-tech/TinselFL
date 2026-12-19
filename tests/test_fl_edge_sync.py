"""End-to-end tests for School-in-a-Box SQLite -> EdgeWorker -> Coordinator sync."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tinsel_edu.concepts import Concept
from tinsel_edu.questions import Question
from tinsel_fl.coordinator_api import (
    CoordinatorConfig,
    create_app_from_env,
    create_coordinator_app,
    parse_school_tokens,
)
from tinsel_fl.edge_worker import EdgePrivacyPolicy, EdgeWorker, PrivacyPolicyError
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


def school_tokens(school_ids):
    return {sid: f"token-for-{sid}" for sid in school_ids}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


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
            school_tokens=school_tokens(school_ids),
        )
    )
    http = TestClient(app)

    workers = [
        EdgeWorker(
            snapshot=snap,
            coordinator_url="http://testserver",
            token=f"token-for-{snap.institution_id}",
            http_client=http,
            policy=EdgePrivacyPolicy(require_dp=False),
        )
        for snap in snapshots
    ]

    while not workers[0].fetch_round()["done"]:
        for worker in workers:
            worker.sync_round()

    final = http.get("/fl/v1/difficulties", headers=bearer("token-for-school_a")).json()

    assert final["rounds_completed"] == expected.rounds
    assert set(final["difficulties"]) == set(expected.difficulties)
    for qid, diff in expected.difficulties.items():
        assert final["difficulties"][qid] == pytest.approx(diff, abs=1e-6)


def test_edge_sync_with_formal_dp_exports_fallback_and_never_sends_raw_ids(
    three_school_dbs, tmp_path: Path
):
    world, db_dir, school_ids = three_school_dbs
    snapshots = [load_school_data(sid, db_dir) for sid in school_ids]

    budget = PrivacyBudget(epsilon=4.0, delta=1e-5, unit="learner")
    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=len(school_ids),
            min_answers=5,
            max_rounds=8,
            privacy_budget=budget,
            school_tokens=school_tokens(school_ids),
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
            token=f"token-for-{snap.institution_id}",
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
    # Every school was asked about every question, and the min_answers rule is
    # applied to noisy counts, so the shared answer counts are not exact.
    true_counts = {
        qid: count for qid, count in _true_counts(snapshots[0]).items() if count >= 5
    }
    first_round = sent_payloads[0]["statistics"]
    assert first_round
    assert any(
        first_round.get(qid, {}).get("answers") != count
        for qid, count in true_counts.items()
    )

    out_file = tmp_path / "edge" / "school_a_calibrated.json"
    exported = workers[0].export_calibrated(out_file, local_fallback=True)
    assert out_file.exists()
    assert exported["privacy"] is not None
    assert exported["privacy"]["epsilon"] <= budget.epsilon + 1e-12
    assert set(exported["difficulties"]) == set(world.authored_difficulty)


def _true_counts(snapshot):
    counts: dict[str, int] = {}
    for row in snapshot.responses:
        counts[row.question_id] = counts.get(row.question_id, 0) + 1
    return counts


def test_coordinator_rejects_bad_token_and_extra_fields(three_school_dbs):
    world, _, _ = three_school_dbs
    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=1,
            school_tokens={"school_a": "top-secret"},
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
            allow_unauthenticated=True,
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


def _payload(school_id, gradient=0.1, curvature=0.2, answers=10):
    return {
        "school_id": school_id,
        "round_id": 1,
        "statistics": {
            "q0": {"gradient": gradient, "curvature": curvature, "answers": answers}
        },
    }


def test_each_school_can_only_submit_under_its_own_name(three_school_dbs):
    world, _, school_ids = three_school_dbs
    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=3,
            school_tokens=school_tokens(school_ids),
            admin_token="admin-token",
        )
    )
    http = TestClient(app)
    token_a = bearer("token-for-school_a")

    # School A cannot pose as school B or as a school that is not registered.
    impostor = http.post("/fl/v1/updates", json=_payload("school_b"), headers=token_a)
    assert impostor.status_code == 403
    unknown = http.post("/fl/v1/updates", json=_payload("school_z"), headers=token_a)
    assert unknown.status_code == 403
    assert http.post("/fl/v1/updates", json=_payload("school_a")).status_code == 401

    # The admin token reads but cannot submit as a school.
    admin = bearer("admin-token")
    as_admin = http.post("/fl/v1/updates", json=_payload("school_a"), headers=admin)
    assert as_admin.status_code == 401
    assert http.get("/fl/v1/round", headers=admin).status_code == 200

    ok = http.post("/fl/v1/updates", json=_payload("school_a"), headers=token_a)
    assert ok.status_code == 200
    assert ok.json()["aggregated"] is False

    # Only the admin may force aggregation before every school has sent.
    assert http.post("/fl/v1/aggregate", headers=token_a).status_code == 403
    assert http.post("/fl/v1/aggregate", headers=admin).status_code == 200


def test_coordinator_rejects_sums_no_honest_school_could_send(three_school_dbs):
    world, _, _ = three_school_dbs
    plain = TestClient(
        create_coordinator_app(
            CoordinatorConfig(
                prior_difficulties=world.authored_difficulty,
                school_tokens={"school_a": "tok-a"},
            )
        )
    )
    headers = bearer("tok-a")

    # Without DP each answer adds at most 1 to |gradient| and 0.25 to curvature.
    for payload in (
        _payload("school_a", gradient=10.5, answers=10),
        _payload("school_a", gradient=-11.0, answers=10),
        _payload("school_a", curvature=2.6, answers=10),
    ):
        response = plain.post("/fl/v1/updates", json=payload, headers=headers)
        assert response.status_code == 400
        assert "honest" in response.json()["detail"]

    edge = _payload("school_a", gradient=-10.0, curvature=2.5, answers=10)
    assert plain.post("/fl/v1/updates", json=edge, headers=headers).status_code == 200

    # With DP the limit allows for clipping plus several noise SDs, no more.
    budget = PrivacyBudget(epsilon=4.0, unit="learner", max_answers_per_learner=4)
    app = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            privacy_budget=budget,
            max_rounds=5,
            school_tokens={"school_a": "tok-a"},
        )
    )
    state = app.state.coordinator
    limit = (
        10 + 6 * state.count_noise_sd
    ) * budget.gradient_clip + 6 * state.gradient_noise_sd
    dp = TestClient(app)
    poisoned = _payload("school_a", gradient=limit + 1.0, answers=10)
    assert dp.post("/fl/v1/updates", json=poisoned, headers=headers).status_code == 400
    noisy = _payload("school_a", gradient=limit - 1.0, answers=10)
    assert dp.post("/fl/v1/updates", json=noisy, headers=headers).status_code == 200


def test_coordinator_needs_school_tokens_and_learner_level_privacy(
    three_school_dbs,
):
    world, _, _ = three_school_dbs

    with pytest.raises(ValueError, match="own token"):
        create_coordinator_app(
            CoordinatorConfig(prior_difficulties=world.authored_difficulty)
        )

    with pytest.raises(ValueError, match="different"):
        create_coordinator_app(
            CoordinatorConfig(
                prior_difficulties=world.authored_difficulty,
                school_tokens={"a": "same-token", "b": "same-token"},
            )
        )

    with pytest.raises(ValueError, match="learner-level"):
        create_coordinator_app(
            CoordinatorConfig(
                prior_difficulties=world.authored_difficulty,
                privacy_budget=PrivacyBudget(epsilon=4.0, unit="record"),
                school_tokens={"a": "tok-a"},
            )
        )


def test_parse_school_tokens():
    assert parse_school_tokens(
        " school_a = aaaaaaaaaaaaaaaa , school_b=bbbbbbbbbbbbbbbb "
    ) == {"school_a": "aaaaaaaaaaaaaaaa", "school_b": "bbbbbbbbbbbbbbbb"}

    for raw, message in (
        ("", "Set TINSEL_FL_SCHOOL_TOKENS"),
        ("school_a", "school_id=token"),
        ("school_a=short", "shorter"),
        ("a=aaaaaaaaaaaaaaaa,a=bbbbbbbbbbbbbbbb", "twice"),
    ):
        with pytest.raises(ValueError, match=message):
            parse_school_tokens(raw)


def test_coordinator_from_env_refuses_a_shared_token_and_record_level(monkeypatch):
    monkeypatch.setenv("TINSEL_FL_SCHOOL_TOKENS", "school_a=aaaaaaaaaaaaaaaa")
    monkeypatch.setenv("TINSEL_FL_TOKEN", "one-token-for-everyone")
    with pytest.raises(ValueError, match="TINSEL_FL_SCHOOL_TOKENS"):
        create_app_from_env()

    monkeypatch.delenv("TINSEL_FL_TOKEN")
    monkeypatch.setenv("TINSEL_FL_DP_UNIT", "record")
    with pytest.raises(ValueError, match="learner"):
        create_app_from_env()

    monkeypatch.setenv("TINSEL_FL_DP_UNIT", "learner")
    monkeypatch.setenv("TINSEL_FL_EPSILON", "4")
    app = create_app_from_env()
    state = app.state.coordinator
    assert state.config.expected_schools == 1
    assert state.config.privacy_budget.unit == "learner"


def _dp_app(world, school_ids, epsilon=4.0, max_rounds=3):
    return create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            expected_schools=len(school_ids),
            min_answers=5,
            max_rounds=max_rounds,
            privacy_budget=PrivacyBudget(epsilon=epsilon, unit="learner"),
            school_tokens=school_tokens(school_ids),
        )
    )


def test_edge_refuses_weaker_privacy_than_its_policy(three_school_dbs):
    world, db_dir, school_ids = three_school_dbs
    snapshot = load_school_data("school_a", db_dir)

    def worker(app, policy=None):
        return EdgeWorker(
            snapshot=snapshot,
            coordinator_url="http://testserver",
            token="token-for-school_a",
            http_client=TestClient(app),
            policy=policy,
        )

    no_dp = create_coordinator_app(
        CoordinatorConfig(
            prior_difficulties=world.authored_difficulty,
            school_tokens=school_tokens(school_ids),
        )
    )
    with pytest.raises(PrivacyPolicyError, match="turned off"):
        worker(no_dp).sync_round()

    loose = _dp_app(world, school_ids, epsilon=20.0)
    with pytest.raises(PrivacyPolicyError, match="epsilon"):
        worker(loose).sync_round()
    # A school can choose a looser limit itself.
    assert worker(loose, EdgePrivacyPolicy(max_epsilon=25.0)).sync_round()

    with pytest.raises(PrivacyPolicyError, match="epsilon"):
        worker(
            _dp_app(world, school_ids, epsilon=4.0), EdgePrivacyPolicy(max_epsilon=1.0)
        ).sync_round()


def test_edge_works_out_its_own_noise_and_stops_at_its_round_budget(
    three_school_dbs,
):
    world, db_dir, school_ids = three_school_dbs
    snapshot = load_school_data("school_a", db_dir)
    app = _dp_app(world, school_ids, max_rounds=3)
    edge = EdgeWorker(
        snapshot=snapshot,
        coordinator_url="http://testserver",
        token="token-for-school_a",
        http_client=TestClient(app),
    )

    state = edge.fetch_round()
    # A coordinator that advertises less noise does not get less noise.
    state["dp"]["gradient_noise_sd"] = 0.0
    state["dp"]["curvature_noise_sd"] = 0.0
    _, g_sd, h_sd, c_sd = edge._checked_privacy(state)
    coordinator = app.state.coordinator
    assert g_sd == pytest.approx(coordinator.gradient_noise_sd)
    assert h_sd == pytest.approx(coordinator.curvature_noise_sd)
    assert c_sd == pytest.approx(coordinator.count_noise_sd)
    assert c_sd > 0

    # Changing the round budget mid-run is refused.
    changed = {**state, "max_rounds": state["max_rounds"] + 10}
    with pytest.raises(PrivacyPolicyError, match="max_rounds"):
        edge._checked_privacy(changed)

    # After sharing max_rounds rounds the school stops, even if asked again.
    edge._rounds_shared = state["max_rounds"]
    with pytest.raises(PrivacyPolicyError, match="already shared"):
        edge._checked_privacy(state)


def test_edge_noise_is_unpredictable_by_default(three_school_dbs):
    import random

    _, db_dir, _ = three_school_dbs
    snapshot = load_school_data("school_a", db_dir)
    edge = EdgeWorker(snapshot=snapshot, coordinator_url="http://testserver")
    assert isinstance(edge._rng, random.SystemRandom)
    edge.close()


def test_a_release_the_coordinator_rejects_still_counts_against_the_budget(
    three_school_dbs,
):
    import httpx

    world, db_dir, school_ids = three_school_dbs
    snapshot = load_school_data("school_a", db_dir)
    http = TestClient(_dp_app(world, school_ids, max_rounds=1))
    # A coordinator that keeps answering 409 to collect extra noisy releases.
    http.post = lambda *args, **kwargs: httpx.Response(409)  # type: ignore[method-assign]
    edge = EdgeWorker(
        snapshot=snapshot,
        coordinator_url="http://testserver",
        token="token-for-school_a",
        http_client=http,
    )

    assert edge.sync_round() is None
    with pytest.raises(PrivacyPolicyError, match="already shared"):
        edge.sync_round()
