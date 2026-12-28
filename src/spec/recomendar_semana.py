"""Indica o melhor dia e a melhor praia dos próximos 7 dias."""

from collections import defaultdict
from datetime import timedelta, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.picos import PICOS, arquivos_mais_recentes


SPEC_DIR = Path("/app/data/spec/stormglass")
RECOMENDACAO_DIR = Path("/app/data/spec/recomendacao_semana")

# Pernambuco não adota horário de verão.
FUSO_PERNAMBUCO = timezone(timedelta(hours=-3))

# Horários com luz do dia (das 5h às 17h) e duração da sessão recomendada.
PRIMEIRA_HORA = 5
ULTIMA_HORA = 16
HORAS_SESSAO = 3

# Dias comparados para indicar a melhor opção da semana.
DIAS_SEMANA = 7

# Notas com diferença menor que esta são tratadas como empate técnico.
MARGEM_EMPATE = 0.5

SCHEMA = pa.schema([
    ("data", pa.date32()),
    ("id_pico", pa.string()),
    ("indicador_surf", pa.float64()),
    ("hora_inicio", pa.int32()),
    ("hora_fim", pa.int32()),
    ("altura_onda_surf", pa.float64()),
    ("periodo_onda", pa.float64()),
    ("velocidade_vento", pa.float64()),
    ("tipo_vento", pa.string()),
    ("melhor_praia_do_dia", pa.bool_()),
    ("melhor_da_semana", pa.bool_()),
    ("data_hora_execucao", pa.timestamp("us", tz="UTC")),
])


def _media(linhas, campo):
    return round(sum(linha[campo] for linha in linhas) / len(linhas), 2)


def melhor_sessao(linhas):
    """Encontra as horas seguidas de maior nota em um dia de um pico."""

    sessoes = [
        linhas[inicio:inicio + HORAS_SESSAO]
        for inicio in range(len(linhas) - HORAS_SESSAO + 1)
    ]

    return max(sessoes, key=lambda sessao: _media(sessao, "indicador_surf"))


def recomendar(registros):
    """
    Resume cada dia e pico pela melhor sessão e marca as melhores opções.

    Usa apenas dias com todos os horários de luz, para que um dia
    incompleto não seja comparado com um dia inteiro. Se a coleta foi feita
    à noite, o próprio dia da coleta fica de fora.
    """

    grupos = defaultdict(list)

    for registro in registros:
        local = registro["data_hora_previsao"].astimezone(FUSO_PERNAMBUCO)

        if (
            PRIMEIRA_HORA <= local.hour <= ULTIMA_HORA
            and registro["indicador_surf"] is not None
        ):
            grupos[local.date(), registro["id_pico"]].append(
                {**registro, "hora": local.hour}
            )

    resumo = []

    for (data, id_pico), linhas in sorted(grupos.items()):
        if len(linhas) != ULTIMA_HORA - PRIMEIRA_HORA + 1:
            continue

        coleta = linhas[0]["data_hora_execucao"].astimezone(FUSO_PERNAMBUCO)
        if (data, ULTIMA_HORA) < (coleta.date(), coleta.hour):
            continue

        sessao = melhor_sessao(sorted(linhas, key=lambda x: x["hora"]))
        tipos = [linha["tipo_vento"] for linha in sessao]

        resumo.append({
            "data": data,
            "id_pico": id_pico,
            "indicador_surf": _media(sessao, "indicador_surf"),
            "hora_inicio": sessao[0]["hora"],
            "hora_fim": sessao[-1]["hora"] + 1,
            "altura_onda_surf": _media(sessao, "altura_onda_surf"),
            "periodo_onda": _media(sessao, "periodo_onda"),
            "velocidade_vento": _media(sessao, "velocidade_vento"),
            "tipo_vento": max(tipos, key=tipos.count),
            "data_hora_execucao": sessao[0]["data_hora_execucao"],
        })

    if not resumo:
        raise ValueError("Nenhum dia completo para recomendar.")

    semana = sorted({linha["data"] for linha in resumo})[:DIAS_SEMANA]
    melhor_semana = max(
        linha["indicador_surf"] for linha in resumo if linha["data"] in semana
    )

    for linha in resumo:
        melhor_dia = max(
            outra["indicador_surf"]
            for outra in resumo
            if outra["data"] == linha["data"]
        )
        linha["melhor_praia_do_dia"] = (
            melhor_dia - linha["indicador_surf"] < MARGEM_EMPATE
        )
        linha["melhor_da_semana"] = (
            linha["data"] in semana
            and melhor_semana - linha["indicador_surf"] < MARGEM_EMPATE
        )

    return resumo


def carregar_ultima_coleta():
    """Lê a coleta mais recente, sem misturar previsões de horários diferentes."""

    arquivos = arquivos_mais_recentes(SPEC_DIR, "stormglass_*.parquet")
    ultima = max(arquivo.name for arquivo in arquivos.values())
    registros = []

    for pico in PICOS:
        arquivo = arquivos.get(pico.id_pico)

        if arquivo is None or arquivo.name != ultima:
            print(f"Aviso: {pico.nome} não está na última coleta e ficou de fora.")
            continue

        registros.extend(pq.ParquetFile(arquivo).read().to_pylist())

    return registros, ultima


def main():
    registros, nome_arquivo = carregar_ultima_coleta()
    resumo = recomendar(registros)

    RECOMENDACAO_DIR.mkdir(parents=True, exist_ok=True)
    arquivo_saida = RECOMENDACAO_DIR / nome_arquivo.replace(
        "stormglass_", "recomendacao_"
    )
    pq.write_table(
        pa.Table.from_pylist(resumo, schema=SCHEMA),
        arquivo_saida,
        compression="zstd",
    )

    nomes = {pico.id_pico: pico.nome for pico in PICOS}

    print("Melhores opções da semana (diferenças pequenas são empate técnico):")

    for linha in sorted(resumo, key=lambda x: -x["indicador_surf"]):
        if linha["melhor_da_semana"]:
            print(
                f"- {linha['data']:%d/%m} em {nomes[linha['id_pico']]}, "
                f"das {linha['hora_inicio']}h às {linha['hora_fim']}h: "
                f"nota {linha['indicador_surf']:.1f}"
            )

    print("\nEvolução por dia (* melhor praia ou empate técnico):")

    for linha in resumo:
        marca = "*" if linha["melhor_praia_do_dia"] else " "
        print(
            f"{marca} {linha['data']:%d/%m} {nomes[linha['id_pico']]:<10} "
            f"nota {linha['indicador_surf']:.1f} | "
            f"{linha['hora_inicio']}h-{linha['hora_fim']}h | "
            f"{linha['altura_onda_surf']:.2f} m | "
            f"{linha['periodo_onda']:.1f} s | "
            f"{linha['velocidade_vento'] * 3.6:.0f} km/h {linha['tipo_vento']}"
        )

    print(f"\nArquivo: {arquivo_saida}")


if __name__ == "__main__":
    main()
