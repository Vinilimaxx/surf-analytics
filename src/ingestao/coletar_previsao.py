import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from src.ingestao.cliente_stormglass import StormglassClient
from src.picos import PICOS


# São mostrados 7 dias. Os outros 2 cobrem o dia da coleta, que já está
# terminando à noite, e um possível atraso da rodada seguinte.
FORECAST_DAYS = 9

# Pernambuco não adota horário de verão.
FUSO_PERNAMBUCO = timezone(timedelta(hours=-3))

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


def calcular_janela(execution_time):
    """Retorna o início e o fim da coleta, em UTC, com dias locais inteiros."""

    inicio = execution_time.astimezone(FUSO_PERNAMBUCO).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    fim = inicio + timedelta(days=FORECAST_DAYS, hours=-1)

    return inicio.astimezone(timezone.utc), fim.astimezone(timezone.utc)


def coletar_pico(client, pico, execution_time):
    """Coleta a previsão de um pico e salva o JSON original na SOR."""

    forecast_start, forecast_end = calcular_janela(execution_time)

    forecast = client.get_forecast(
        latitude=pico.latitude,
        longitude=pico.longitude,
        params=PARAMS,
        start=forecast_start.strftime("%Y-%m-%dT%H:%M:%S"),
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
