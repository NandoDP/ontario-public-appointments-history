from datetime import datetime, timezone
from pathlib import Path

from capture import capture, download
from dagster import (
    AssetExecutionContext,
    AssetKey,
    AssetSelection,
    Definitions,
    MaterializeResult,
    MetadataValue,
    ScheduleDefinition,
    asset,
    define_asset_job,
)
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets


transform_dir = Path(__file__).resolve().parent.parent / "transform"
data_dir = transform_dir.parent / "data"
dbt_project = DbtProject(
    project_dir=transform_dir,
    profiles_dir=transform_dir,
)
dbt_project.prepare_if_dev()


@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project)
def dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


@asset(key=AssetKey(["raw_appointments", "appointments"]))
def capture_appointments(context: AssetExecutionContext) -> MaterializeResult:
    raw, source_filename = download()
    entry = capture(raw, source_filename, data_dir, datetime.now(timezone.utc))
    context.log.info(
        "Captured %s rows for %s (%s vacant)",
        entry["rows"],
        entry["capture_date"],
        entry["vacant_rows"],
    )
    return MaterializeResult(
        metadata={
            "capture_date": MetadataValue.text(entry["capture_date"]),
            "rows": MetadataValue.int(int(entry["rows"])),
            "vacant_rows": MetadataValue.int(int(entry["vacant_rows"])),
            "sha256": MetadataValue.text(entry["sha256"]),
        }
    )


all_assets_job = define_asset_job(
    name="all_assets_job",
    selection=AssetSelection.all(),
)
daily_schedule = ScheduleDefinition(
    name="daily_schedule",
    job=all_assets_job,
    cron_schedule="17 10 * * *",
    execution_timezone="UTC",
)


defs = Definitions(
    assets=[capture_appointments, dbt_models],
    jobs=[all_assets_job],
    schedules=[daily_schedule],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
