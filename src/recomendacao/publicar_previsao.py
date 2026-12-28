"""Gera os arquivos de nome fixo lidos pelo dashboard."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.picos import arquivos_mais_recentes
from src.recomendacao.recomendar_semana import RECOMENDACAO_DIR, SPEC_DIR


PUBLICACAO_DIR = Path("/app/data/spec/publicacao")


def main():
    """
    Junta a última coleta dos picos em um arquivo por horário e copia a
    recomendação dessa mesma coleta. Cada rodada substitui a anterior.
    """

    arquivos = arquivos_mais_recentes(SPEC_DIR, "stormglass_*.parquet")
    ultima = max(arquivo.name for arquivo in arquivos.values())

    previsao = pa.concat_tables([
        pq.ParquetFile(arquivo).read()
        for arquivo in arquivos.values()
        if arquivo.name == ultima
    ])
    recomendacao = pq.ParquetFile(
        RECOMENDACAO_DIR / ultima.replace("stormglass_", "recomendacao_")
    ).read()

    PUBLICACAO_DIR.mkdir(parents=True, exist_ok=True)

    for nome, tabela in (
        ("previsao_semana", previsao),
        ("recomendacao_semana", recomendacao),
    ):
        destino = PUBLICACAO_DIR / f"{nome}.parquet"
        pq.write_table(tabela, destino, compression="zstd")
        print(f"{destino}: {tabela.num_rows} registros")


if __name__ == "__main__":
    main()
