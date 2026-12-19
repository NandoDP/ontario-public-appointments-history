from dagster import AssetKey

from orchestration.definitions import defs


EXPECTED_ASSET_KEYS = {
    AssetKey(["raw_appointments", "appointments"]),
    AssetKey("stg_appointments"),
    AssetKey("int_seat_groups"),
    AssetKey("seat_group_history"),
}


def test_definitions_register_expected_assets():
    asset_graph = defs.resolve_asset_graph()

    assert asset_graph.get_all_asset_keys() == EXPECTED_ASSET_KEYS


def test_staging_appointments_depends_on_raw_capture():
    asset_graph = defs.resolve_asset_graph()
    staging_node = asset_graph.get(AssetKey("stg_appointments"))
    parent_keys = {node.key for node in asset_graph.get_parents(staging_node)}

    assert AssetKey(["raw_appointments", "appointments"]) in parent_keys


def test_definitions_register_asset_job_and_schedule():
    repository = defs.get_repository_def()

    assert repository.has_job("all_assets_job")
    assert repository.has_schedule_def("daily_schedule")
