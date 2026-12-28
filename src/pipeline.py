"""Rodada diária: atualiza a previsão dos próximos 7 dias."""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from src.ingestao import coletar_previsao
from src.qualidade import verificar_previsao
from src.recomendacao import publicar_previsao, recomendar_semana
from src.transformacao import transformacao_sot, transformacao_spec


LOG_DIR = Path("/app/data/logs")

ETAPAS = (
    ("coleta", coletar_previsao.main),
    ("SOT", transformacao_sot.main),
    ("SPEC", transformacao_spec.main),
    ("qualidade", verificar_previsao.main),
    ("recomendacao", recomendar_semana.main),
    ("publicacao", publicar_previsao.main),
)


def executar(etapas):
    """
    Executa as etapas em ordem e para na primeira falha.

    Como a publicação é a última etapa, uma falha mantém a previsão
    publicada anteriormente.
    """

    for nome, etapa in etapas:
        logging.info("Etapa %s: início", nome)

        try:
            etapa()
        except (Exception, SystemExit) as erro:
            logging.error("Etapa %s: falha: %s", nome, erro)
            return False

        logging.info("Etapa %s: concluída", nome)

    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sem-coleta",
        action="store_true",
        help="reprocessa a última coleta sem gastar chamadas da API",
    )
    argumentos = parser.parse_args()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(
                LOG_DIR / f"pipeline_{datetime.now():%Y-%m}.log",
                encoding="utf-8",
            ),
        ],
    )

    etapas = ETAPAS[1:] if argumentos.sem_coleta else ETAPAS

    if not executar(etapas):
        sys.exit(1)

    logging.info("Previsão da semana atualizada")


if __name__ == "__main__":
    main()
