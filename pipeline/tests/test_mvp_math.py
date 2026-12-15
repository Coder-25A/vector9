from pipeline.build_mvp_data import (
    evidence_kind,
    extract_item_names,
    nearest_callout,
    project_xy,
    wilson_ci,
)


def test_wilson_ci_handles_empty_and_nonempty_samples():
    assert wilson_ci(0, 0) == (0.0, 0.0)
    assert wilson_ci(5, 10) == (0.2366, 0.7634)


def test_project_xy_applies_map_transform_and_rounds():
    map_transform = {
        "xMultiplier": 0.1,
        "xScalarToAdd": 0.2,
        "yMultiplier": -0.2,
        "yScalarToAdd": 0.5,
    }

    assert project_xy(12.3456, 8.7654, map_transform) == (1.0765, -1.9691)


def test_nearest_callout_uses_closest_named_location():
    callouts = [
        {
            "location": {"x": 8, "y": 4},
            "superRegionName": "A",
            "regionName": "Site",
        },
        {"location": {"x": 2, "y": 2}, "regionName": "Mid"},
        {"regionName": "No Location"},
    ]

    assert nearest_callout(2, 2.1, callouts) == "Mid"
    assert nearest_callout(2, 2, []) == "Unknown"


def test_evidence_kind_uses_accurate_placement_and_smoke_labels():
    assert evidence_kind("Trapwire") == "Placement Proxy (Deploy Pos)"
    assert evidence_kind("Dark-Cover") == "Cast Origin (Map Smoke)"
    assert evidence_kind("Recon Bolt") == "Cast Origin"


def test_extract_item_names_supports_inventory_shapes_and_ignores_invalid_items():
    inventory = {
        "items": [
            {"id": "Vandal"},
            {"name": "Heavy Shields"},
            {"id": "", "name": "Ghost"},
            "invalid item",
            {},
        ]
    }

    assert extract_item_names(inventory) == {"vandal", "heavy shields", "ghost"}
    assert extract_item_names([{"name": "Classic"}]) == {"classic"}
    assert extract_item_names(None) == set()