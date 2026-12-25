import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .cliente_stormglass import StormglassClient


LATITUDE = -8.52576
LONGITUDE = -35.00520

FORECAST_DAYS = 7

PARAMS = [
    "waveHeight",
    "waveDirection",
    "wavePeriod",
    "swellHeight",
    "swellDirection",
    "swellPeriod",
    "windSpeed",
    "windDirection",
    "gust",
    "seaLevel",
    "waterTemperature",
    "precipitation",
]

DATA_DIR = Path("/app/data/sor/stormglass")


def main():
    client = StormglassClient()

    execution_time = datetime.now(timezone.utc)
    forecast_end = execution_time + timedelta(days=FORECAST_DAYS)

    start = execution_time.strftime("%Y-%m-%dT%H:%M:%S")
    end = forecast_end.strftime("%Y-%m-%dT%H:%M:%S")

    print("Iniciando ingestão Stormglass...")
    print(f"Início UTC: {start}")
    print(f"Fim UTC: {end}")

    forecast = client.get_forecast(
        latitude=LATITUDE,
        longitude=LONGITUDE,
        params=PARAMS,
        start=start,
        end=end,
    )

    file_name = (
        f"stormglass_{execution_time.strftime('%Y%m%dT%H%M%SZ')}.json"
    )

    output_dir = DATA_DIR / execution_time.strftime("%Y/%m/%d")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / file_name

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            forecast,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print("\nIngestão concluída!")
    print(f"Registros recebidos: {len(forecast.get('hours', []))}")
    print(f"Arquivo salvo: {output_file}")


if __name__ == "__main__":
    main()