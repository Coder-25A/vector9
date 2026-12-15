import json

from pipeline.build_mvp_data import card_classification, circuit_for_team, leave_one_out_baseline
from pipeline.validate_etl import validate_outputs


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def make_valid_outputs(tmp_path):
    data_root = tmp_path / "data"
    snapshot = tmp_path / "snapshot.json"
    write_json(snapshot, {"maps": {"ascent": {}}})
    write_json(data_root / "index.json", {"teams": [{"maps": [{"map": "ascent"}]}]})
    write_json(data_root / "league_baselines.json", {"circuits": {}})
    write_json(
        data_root / "teams" / "team-1.json",
        {
            "maps": {
                "ascent": {
                    "sides": {
                        "defender": {
                            "tellCards": [
                                {
                                    "tag": "TELL-",
                                    "rounds": 0,
                                    "totalRounds": 10,
                                    "matches": 3,
                                    "evidence": "Placement Proxy (Deploy Pos)",
                                }
                            ],
                            "operator": {
                                "anchors": [
                                    {"rounds": 2, "matches": 1, "evidence": "Buy-End Anchor"}
                                ]
                            },
                        }
                    }
                }
            }
        },
    )
    return data_root, snapshot


def gate_result(data_root, snapshot, gate_name):
    return next(row for row in validate_outputs(data_root, snapshot) if row[0] == gate_name)


def test_validate_outputs_passes_synthetic_data(tmp_path):
    data_root, snapshot = make_valid_outputs(tmp_path)

    assert all(passed for _, passed, _ in validate_outputs(data_root, snapshot))


def test_gate1_rejects_map_absent_from_snapshot(tmp_path):
    data_root, snapshot = make_valid_outputs(tmp_path)
    write_json(data_root / "index.json", {"teams": [{"maps": [{"map": "bind"}]}]})

    assert gate_result(data_root, snapshot, "Gate 1")[1] is False


def test_gate2_rejects_nonfinite_and_out_of_range_rates(tmp_path):
    data_root, snapshot = make_valid_outputs(tmp_path)
    write_json(data_root / "teams" / "team-1.json", {"rate": 1.1, "value": float("inf")})

    assert gate_result(data_root, snapshot, "Gate 2")[1] is False


def test_gate3_rejects_empty_samples_and_misleading_evidence(tmp_path):
    data_root, snapshot = make_valid_outputs(tmp_path)
    write_json(
        data_root / "teams" / "team-1.json",
        {
            "maps": {
                "ascent": {
                    "sides": {
                        "defender": {
                            "tellCards": [{"rounds": 0, "matches": 0, "evidence": "Confirmed Placement"}],
                            "operator": {"anchors": []},
                        }
                    }
                }
            }
        },
    )

    assert gate_result(data_root, snapshot, "Gate 3")[1] is False


def test_gate4_rejects_missing_or_oversized_payloads(tmp_path):
    data_root, snapshot = make_valid_outputs(tmp_path)
    payload = b'{"teams":[]}'
    (data_root / "index.json").write_bytes(payload + b" " * (50 * 1024 - len(payload)))

    assert gate_result(data_root, snapshot, "Gate 4")[1] is False


def test_gate5_runs_independently_on_synthetic_swapped_axes():
    from pipeline.validate_etl import gate5_swapped_axis_projection

    assert gate5_swapped_axis_projection()[0] is True


def test_card_classification_requires_sample_and_leave_one_out_evidence():
    assert card_classification(
        rounds=8,
        total_rounds=20,
        matches=3,
        wilson_low=0.35,
        wilson_high=0.7,
        baseline_rate=0.2,
        baseline_rounds=40,
        agent_played=True,
    ) == "TELL+"
    assert card_classification(
        rounds=0,
        total_rounds=20,
        matches=3,
        wilson_low=0,
        wilson_high=0.16,
        baseline_rate=0.25,
        baseline_rounds=40,
        agent_played=True,
    ) == "TELL-"
    assert card_classification(
        rounds=1,
        total_rounds=4,
        matches=1,
        wilson_low=0,
        wilson_high=1,
        baseline_rate=None,
        baseline_rounds=0,
        agent_played=True,
    ) == "Top Observed Habit"


def test_leave_one_out_baseline_excludes_target_and_other_circuit():
    setup = ("cypher", "trapwire", "A Site")
    records = {
        ("target", "ascent", "defender"): {
            "rounds": 10,
            "series": {"target-series"},
            "setups": {setup: {"rounds": 8, "wins": 6}},
        },
        ("peer", "ascent", "defender"): {
            "rounds": 20,
            "series": {"peer-series"},
            "setups": {setup: {"rounds": 6, "wins": 3}},
        },
        ("gc", "ascent", "defender"): {
            "rounds": 30,
            "series": {"gc-series"},
            "setups": {setup: {"rounds": 25, "wins": 20}},
        },
    }

    baseline = leave_one_out_baseline(
        records,
        {"target": "vct_americas", "peer": "vct_americas", "gc": "game_changers"},
        "target",
        "ascent",
        "defender",
    )

    assert baseline["rounds"] == 20
    assert baseline["matches"] == 1
    assert baseline["setups"][setup] == {
        "rate": 0.3,
        "winRate": 0.5,
        "rounds": 20,
        "matches": 1,
    }


def test_circuit_classifier_uses_events_and_keeps_unknowns_unassigned():
    assert circuit_for_team("VCT Americas Stage 1") == "vct_americas"
    assert circuit_for_team("Game Changers Championship") == "game_changers"
    assert circuit_for_team("Open Qualifier") is None