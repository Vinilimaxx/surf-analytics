import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from src.ingestao.cliente_stormglass import StormglassClient
from src.picos import PICOS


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


def coletar_pico(client, pico, execution_time):
    """Coleta a previsão de um pico e salva o JSON original na SOR."""

    forecast_end = execution_time + timedelta(days=FORECAST_DAYS)

    forecast = client.get_forecast(
        latitude=pico.latitude,
        longitude=pico.longitude,
        params=PARAMS,
        start=execution_time.strftime("%Y-%m-%dT%H:%M:%S"),
        end=forecast_end.strftime("%Y-%m-%dT%H:%M:%S"),
    )

    output_dir = (
        DATA_DIR
        / pico.id_pico
        / execution_time.strftime("%Y/%m/%d")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = (
        output_dir
        / f"stormglass_{execution_time.strftime('%Y%m%dT%H%M%SZ')}.json"
    )

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            forecast,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print(f"{pico.nome}: {len(forecast.get('hours', []))} registros")
    print(f"Arquivo salvo: {output_file}")

    return output_file


def main():
    client = StormglassClient()

    # O mesmo horário identifica a coleta de todos os picos.
    execution_time = datetime.now(timezone.utc)

    print(f"Iniciando ingestão Stormglass: {execution_time:%Y-%m-%d %H:%M:%S} UTC")

    falhas = []

    for pico in PICOS:
        try:
            coletar_pico(client, pico, execution_time)
        except requests.RequestException as erro:
            # A falha de um pico não impede a coleta dos demais.
            print(f"{pico.nome}: falha na coleta ({erro})", file=sys.stderr)
            falhas.append(pico.nome)

    if falhas:
        sys.exit(f"Ingestão incompleta. Picos com falha: {', '.join(falhas)}")

    print("Ingestão concluída!")


if __name__ == "__main__":
    main()
