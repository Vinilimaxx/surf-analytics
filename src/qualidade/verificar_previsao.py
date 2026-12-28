"""Verificações que impedem o uso de uma previsão com dados ruins."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyarrow.parquet as pq

from src.picos import PICOS, arquivos_mais_recentes


SPEC_DIR = Path("/app/data/spec/stormglass")

# O dia da coleta e os 7 seguintes.
HORAS_ESPERADAS = 8 * 24
IDADE_MAXIMA = timedelta(hours=24)

# Limites físicos amplos: servem para pegar erros, não mar incomum.
FAIXAS = {
    "altura_onda": (0, 15),
    "periodo_onda": (1, 30),
    "velocidade_vento": (0, 60),
    "direcao_vento": (0, 360),
    "indicador_surf": (0, 10),
}


class DadosInvalidos(Exception):
    """A última previsão não passou nas verificações."""


def verificar_registros(id_pico, registros, agora):
    """Retorna a lista de problemas encontrados na previsão de um pico."""

    if not registros:
        return [f"{id_pico}: nenhum registro"]

    problemas = []
    horarios = sorted(linha["data_hora_previsao"] for linha in registros)

    if {linha["id_pico"] for linha in registros} != {id_pico}:
        problemas.append(f"{id_pico}: há registros de outro pico")

    if len(set(horarios)) != len(horarios):
        problemas.append(f"{id_pico}: há horários repetidos")

    if any(
        depois - antes > timedelta(hours=1)
        for antes, depois in zip(horarios, horarios[1:])
    ):
        problemas.append(f"{id_pico}: faltam horários na sequência")

    if len(horarios) < HORAS_ESPERADAS:
        problemas.append(
            f"{id_pico}: {len(horarios)} horários, "
            f"esperados ao menos {HORAS_ESPERADAS}"
        )

    if agora - registros[0]["data_hora_execucao"] > IDADE_MAXIMA:
        problemas.append(f"{id_pico}: a última coleta tem mais de 24 horas")

    for campo, (minimo, maximo) in FAIXAS.items():
        valores = [linha[campo] for linha in registros]

        if None in valores:
            problemas.append(f"{id_pico}: {campo} tem valores nulos")

        if any(
            valor is not None and not minimo <= valor <= maximo
            for valor in valores
        ):
            problemas.append(
                f"{id_pico}: {campo} fora da faixa de {minimo} a {maximo}"
            )

    return problemas


def main():
    arquivos = arquivos_mais_recentes(SPEC_DIR, "stormglass_*.parquet")
    ultima = max(arquivo.name for arquivo in arquivos.values())
    agora = datetime.now(timezone.utc)
    problemas = []

    for pico in PICOS:
        arquivo = arquivos.get(pico.id_pico)

        if arquivo is None or arquivo.name != ultima:
            problemas.append(f"{pico.id_pico}: ausente da última coleta")
            continue

        registros = pq.ParquetFile(arquivo).read().to_pylist()
        problemas.extend(verificar_registros(pico.id_pico, registros, agora))

    if problemas:
        raise DadosInvalidos("; ".join(problemas))

    print(f"Qualidade aprovada para {len(PICOS)} picos: {ultima}")


if __name__ == "__main__":
    main()
