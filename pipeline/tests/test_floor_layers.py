import random

from pipeline.build_mvp_data import floor_layer, map_floor_z, median_z


def test_map_floor_z_uses_nearest_rank_tenth_percentile():
    assert map_floor_z(list(range(1, 12))) == 2
    assert map_floor_z([]) == 0.0


def test_floor_layer_uses_height_above_floor_thresholds():
    assert floor_layer(149, 0) == "Ground"
    assert floor_layer(150, 0) == "Mid"
    assert floor_layer(449, 0) == "Mid"
    assert floor_layer(450, 0) == "High"


def test_floor_reference_is_deterministic_under_input_shuffle():
    values = [120.0, -40.0, 230.0, 80.0, 510.0, 315.0, 5.0]
    shuffled = values.copy()
    random.Random(42).shuffle(shuffled)

    assert map_floor_z(values) == map_floor_z(shuffled)
    assert median_z(values) == median_z(shuffled)
    assert median_z(values) == 120.0