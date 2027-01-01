from dataclasses import dataclass
from pathlib import Path

BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"
ZONE_LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"


@dataclass(frozen=True)
class IngestionConfig:
    months: tuple[str, ...] = ("2024-01", "2024-02", "2024-03")
    raw_dir: Path = Path("raw")
    max_retries: int = 3
    backoff_seconds: float = 1.0
    timeout_seconds: int = 60

    def trip_url(self, year_month: str) -> str:
        return f"{BASE_URL}/yellow_tripdata_{year_month}.parquet"

    def trip_dest(self, year_month: str) -> Path:
        year, month = year_month.split("-")
        return (
            self.raw_dir
            / "yellow"
            / f"year={year}"
            / f"month={month}"
            / f"yellow_tripdata_{year_month}.parquet"
        )

    def zone_lookup_dest(self) -> Path:
        return self.raw_dir / "reference" / "taxi_zone_lookup.csv"
