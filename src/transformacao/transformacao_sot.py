
import json
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.picos import PICOS, arquivos_mais_recentes


# ============================================================
# CONFIGURAÇÕES
# ============================================================

SOR_DIR = Path("/app/data/sor/stormglass")
SOT_DIR = Path("/app/data/sot/stormglass")

# Fontes prioritárias e fallback por parâmetro.
SOURCE_PRIORITY = {
    "waveHeight": ("noaa", "sg"),
    "waveDirection": ("noaa", "sg"),
    "wavePeriod": ("noaa", "sg"),
    "swellHeight": ("noaa", "sg"),
    "swellDirection": ("noaa", "sg"),
    "swellPeriod": ("noaa", "sg"),
    "windSpeed": ("noaa", "sg"),
    "windDirection": ("noaa", "sg"),
    "gust": ("noaa", "sg"),
    "seaLevel": ("noaa", "meto"),
    "waterTemperature": ("noaa", "meto"),
    "precipitation": ("noaa", "sg"),
}

# Nomes padronizados na SOT.
COLUMN_NAMES = {
    "waveHeight": "wave_height",
    "waveDirection": "wave_direction",
    "wavePeriod": "wave_period",
    "swellHeight": "swell_height",
    "swellDirection": "swell_direction",
    "swellPeriod": "swell_period",
    "windSpeed": "wind_speed",
    "windDirection": "wind_direction",
    "gust": "gust",
    "seaLevel": "sea_level",
    "waterTemperature": "water_temperature",
    "precipitation": "precipitation",
}


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def parse_execution_time(file_path):
    """Extrai o horário da execução a partir do nome do arquivo."""

    timestamp = file_path.stem.replace("stormglass_", "")

    return datetime.strptime(
        timestamp,
        "%Y%m%dT%H%M%SZ"
    ).replace(tzinfo=timezone.utc)


def parse_forecast_time(value):
    """Converte o horário da previsão para UTC."""

    forecast_time = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if forecast_time.tzinfo is None:
        forecast_time = forecast_time.replace(
            tzinfo=timezone.utc
        )

    return forecast_time.astimezone(timezone.utc)


def select_source(hour, parameter):
    """
    Seleciona o valor disponível conforme a prioridade
    de fontes definida para cada parâmetro.
    """

    available_sources = hour.get(parameter, {})

    for source in SOURCE_PRIORITY[parameter]:
        value = available_sources.get(source)

        if value is not None:
            return float(value), source

    return None, None


def validar_coordenadas(raw_data, id_pico):
    """Confere se o JSON foi coletado no ponto cadastrado para o pico."""

    pico = next(pico for pico in PICOS if pico.id_pico == id_pico)
    meta = raw_data.get("meta", {})
    coletado = (meta.get("lat"), meta.get("lng"))

    if coletado != (pico.latitude, pico.longitude):
        raise ValueError(
            f"Coordenadas {coletado} não correspondem ao pico {id_pico}."
        )


# ============================================================
# TRANSFORMAÇÃO SOR -> SOT
# ============================================================

def transform_file(input_file, id_pico):

    print(f"Lendo arquivo SOR: {input_file.name}")

    with input_file.open("r", encoding="utf-8") as file:
        raw_data = json.load(file)

    validar_coordenadas(raw_data, id_pico)

    execution_time = parse_execution_time(input_file)

    hours = raw_data.get("hours", [])

    if not hours:
        raise ValueError("O arquivo SOR não possui registros horários.")

    rows = []

    for hour in hours:

        row = {
            "id_pico": id_pico,
            "forecast_time": parse_forecast_time(hour["time"]),
            "execution_time": execution_time,
        }

        for parameter, column in COLUMN_NAMES.items():

            value, source = select_source(hour, parameter)

            row[column] = value
            row[f"{column}_source"] = source

        rows.append(row)

    # ========================================================
    # SCHEMA PARQUET
    # ========================================================

    fields = [
        pa.field("id_pico", pa.string(), nullable=False),
        pa.field(
            "forecast_time",
            pa.timestamp("us", tz="UTC"),
            nullable=False,
        ),
        pa.field(
            "execution_time",
            pa.timestamp("us", tz="UTC"),
            nullable=False,
        ),
    ]

    for column in COLUMN_NAMES.values():

        fields.append(
            pa.field(column, pa.float64(), nullable=True)
        )

        fields.append(
            pa.field(f"{column}_source", pa.string(), nullable=True)
        )

    schema = pa.schema(fields)

    table = pa.Table.from_pylist(
        rows,
        schema=schema,
    )

    # ========================================================
    # GRAVAÇÃO NA SOT
    # ========================================================

    output_dir = (
        SOT_DIR
        / id_pico
        / execution_time.strftime("%Y/%m/%d")
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
        output_dir
        / f"{input_file.stem}.parquet"
    )

    pq.write_table(
        table,
        output_file,
        compression="zstd",
    )

    print("\nTransformação concluída!")
    print(f"Registros processados: {table.num_rows}")
    print(f"Colunas geradas: {table.num_columns}")
    print(f"Arquivo SOT: {output_file}")

    return output_file


# ============================================================
# EXECUÇÃO
# ============================================================

def main():

    latest_files = arquivos_mais_recentes(SOR_DIR, "stormglass_*.json")

    for id_pico, input_file in latest_files.items():
        transform_file(input_file, id_pico)


if __name__ == "__main__":
    main()
