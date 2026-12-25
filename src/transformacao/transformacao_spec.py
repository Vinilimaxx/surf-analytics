from collections import Counter
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.picos import arquivos_mais_recentes
from src.spec.regras_surf import calcular_altura_onda_surf


# ============================================================
# CONFIGURAÇÕES
# ============================================================

SOT_DIR = Path("/app/data/sot/stormglass")
SPEC_DIR = Path("/app/data/spec/stormglass")


# ============================================================
# MAPEAMENTO DOS CAMPOS DA SOT PARA A SPEC
# ============================================================

COLUMN_RENAME = {
    "id_pico": "id_pico",
    "forecast_time": "data_hora_previsao",
    "execution_time": "data_hora_execucao",
    "wave_height": "altura_onda",
    "wave_direction": "direcao_onda",
    "wave_period": "periodo_onda",
    "swell_height": "altura_ondulacao",
    "swell_direction": "direcao_ondulacao",
    "swell_period": "periodo_ondulacao",
    "wind_speed": "velocidade_vento",
    "wind_direction": "direcao_vento",
    "gust": "rajada_vento",
    "sea_level": "nivel_do_mar",
    "water_temperature": "temperatura_agua",
    "precipitation": "precipitacao",
}


# ============================================================
# CONSOLIDAÇÃO DAS FONTES
# ============================================================

def consolidate_sources(table: pa.Table) -> list[str | None]:
    """Consolida as fontes individuais em uma coluna por registro."""

    source_columns = [
        column_name
        for column_name in table.column_names
        if column_name.endswith("_source")
    ]

    if not source_columns:
        raise ValueError(
            "Nenhuma coluna de origem (*_source) foi encontrada na SOT."
        )

    source_values = {
        column_name: table[column_name].to_pylist()
        for column_name in source_columns
    }

    consolidated_sources = []

    for row_index in range(table.num_rows):

        sources_for_row = []
        seen_sources = set()

        for column_name in source_columns:

            source = source_values[column_name][row_index]

            if source is None:
                continue

            source = str(source).strip()

            if source and source not in seen_sources:
                sources_for_row.append(source)
                seen_sources.add(source)

        consolidated_sources.append(
            ", ".join(sources_for_row) or None
        )

    return consolidated_sources


# ============================================================
# TRANSFORMAÇÃO SOT -> SPEC
# ============================================================

def transformar_arquivo(arquivo_sot: Path) -> Path:
    """Gera o arquivo da SPEC correspondente a um arquivo da SOT."""

    print(f"Arquivo SOT: {arquivo_sot}")

    tabela = pq.read_table(arquivo_sot)

    # Verifica se todos os campos esperados existem.
    campos_ausentes = (
        set(COLUMN_RENAME) - set(tabela.column_names)
    )

    if campos_ausentes:
        raise ValueError(
            "Campos obrigatórios ausentes na SOT: "
            f"{sorted(campos_ausentes)}"
        )

    # Consolida as fontes individuais.
    fontes_consolidadas = consolidate_sources(tabela)

    # Identifica as colunas de fontes.
    colunas_fonte = [
        coluna
        for coluna in tabela.column_names
        if coluna.endswith("_source")
    ]

    # Remove as fontes individuais.
    colunas_dados = [
        coluna
        for coluna in tabela.column_names
        if coluna not in colunas_fonte
    ]

    tabela_spec = tabela.select(colunas_dados)

    # Renomeia os campos para português.
    novos_nomes = [
        COLUMN_RENAME.get(coluna, coluna)
        for coluna in tabela_spec.column_names
    ]

    tabela_spec = tabela_spec.rename_columns(novos_nomes)

    # Aplica a regra de negócio da altura da onda de surf.
    tabela_spec = tabela_spec.append_column(
        "altura_onda_surf",
        calcular_altura_onda_surf(tabela_spec["altura_onda"]),
    )

    # Adiciona uma única coluna consolidada de fontes.
    tabela_spec = tabela_spec.append_column(
        "fontes",
        pa.array(
            fontes_consolidadas,
            type=pa.string(),
        ),
    )

    # Define o caminho de saída.
    caminho_relativo = arquivo_sot.relative_to(SOT_DIR)

    arquivo_spec = SPEC_DIR / caminho_relativo

    arquivo_spec.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Grava o Parquet.
    pq.write_table(
        tabela_spec,
        arquivo_spec,
        compression="zstd",
    )

    # Exibe os resultados.
    print("\nTransformação SOT -> SPEC concluída!")
    print(f"Registros: {tabela_spec.num_rows}")
    print(f"Colunas: {tabela_spec.num_columns}")
    print(f"Arquivo SPEC: {arquivo_spec}")

    print("\nCampos gerados:")

    for coluna in tabela_spec.column_names:
        print(f"- {coluna}")

    print("\nDistribuição das fontes consolidadas:")

    contagem_fontes = Counter(fontes_consolidadas)

    for combinacao, quantidade in sorted(
        contagem_fontes.items(),
        key=lambda item: str(item[0]),
    ):
        print(f"- {combinacao}: {quantidade} registros")

    return arquivo_spec


def main() -> None:

    arquivos = arquivos_mais_recentes(SOT_DIR, "stormglass_*.parquet")

    for arquivo_sot in arquivos.values():
        transformar_arquivo(arquivo_sot)


if __name__ == "__main__":
    main()