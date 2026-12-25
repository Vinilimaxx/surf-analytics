"""Dashboard do Surf Analytics: melhor dia e melhor praia da semana."""

import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


DADOS_LOCAIS = Path(__file__).parent.parent / "data/spec/publicacao"
DADOS_PUBLICADOS = (
    "https://raw.githubusercontent.com/Vinilimaxx/surf-analytics/dados"
)

FUSO = "America/Recife"
DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

# A cor acompanha a praia em todos os gráficos.
PRAIAS = {"maracaipe": "Maracaípe", "itapuama": "Itapuama", "cupe": "Cupe"}
CORES = {
    "light": ["#257de0", "#f47230", "#00b894"],
    "dark": ["#338ced", "#e76624", "#00a888"],
}

MEDIDAS = {
    "Nota": ("indicador_surf", "Nota (0 a 10)", ".1f"),
    "Altura": ("altura_onda_surf", "Altura da onda (m)", ".2f"),
    "Período": ("periodo_onda", "Período (s)", ".1f"),
    "Vento": ("vento_kmh", "Vento (km/h)", ".0f"),
}


def numero(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")


def rotulo_dia(data):
    return f"{DIAS[data.weekday()]} {data:%d/%m}"


@st.cache_data(ttl="1h", show_spinner="Carregando a previsão...")
def carregar():
    origem = os.getenv("SURF_DADOS") or (
        str(DADOS_LOCAIS) if DADOS_LOCAIS.exists() else DADOS_PUBLICADOS
    )

    previsao = pd.read_parquet(f"{origem}/previsao_semana.parquet")
    recomendacao = pd.read_parquet(f"{origem}/recomendacao_semana.parquet")

    local = previsao["data_hora_previsao"].dt.tz_convert(FUSO)
    previsao["dia"] = local.dt.date
    previsao["hora"] = local.dt.hour
    recomendacao["dia"] = pd.to_datetime(recomendacao["data"]).dt.date

    for tabela in (previsao, recomendacao):
        tabela["praia"] = tabela["id_pico"].map(PRAIAS)
        tabela["vento_kmh"] = tabela["velocidade_vento"] * 3.6

    recomendacao["rotulo"] = recomendacao["dia"].map(rotulo_dia)
    recomendacao["horario"] = (
        recomendacao["hora_inicio"].astype(str)
        + "h às "
        + recomendacao["hora_fim"].astype(str)
        + "h"
    )

    return previsao, recomendacao


def cor_praia():
    tema = st.context.theme.type or "light"

    return alt.Color(
        "praia:N",
        title=None,
        scale=alt.Scale(domain=list(PRAIAS.values()), range=CORES[tema]),
        legend=alt.Legend(orient="top"),
    )


def mostrar_destaque(recomendacao):
    ordenada = recomendacao.sort_values("indicador_surf", ascending=False)
    melhor = ordenada.iloc[0]

    st.subheader(
        f"Melhor opção: {rotulo_dia(melhor['dia'])}, "
        f"{melhor['horario']}, em {melhor['praia']}"
    )

    for coluna, (titulo, valor) in zip(st.columns(4), (
        ("Nota", f"{numero(melhor['indicador_surf'])} de 10"),
        ("Altura da onda", f"{numero(melhor['altura_onda_surf'], 2)} m"),
        ("Período", f"{numero(melhor['periodo_onda'])} s"),
        (
            f"Vento {melhor['tipo_vento']}",
            f"{numero(melhor['vento_kmh'], 0)} km/h",
        ),
    )):
        coluna.metric(titulo, valor)

    empatadas = ordenada[ordenada["melhor_da_semana"]].iloc[1:]

    if not empatadas.empty:
        opcoes = "; ".join(
            f"{linha.praia}, {linha.rotulo}, {linha.horario} "
            f"(nota {numero(linha.indicador_surf)})"
            for linha in empatadas.itertuples()
        )
        st.info(
            f"**Empate técnico:** a diferença é menor que 0,5 ponto. "
            f"Também valem: {opcoes}."
        )


def mostrar_semana(recomendacao):
    st.subheader("Evolução da semana")
    st.caption("Nota da melhor sessão de 3 horas de cada dia, entre 5h e 17h.")

    grafico = alt.Chart(recomendacao).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X(
            "rotulo:N",
            title=None,
            sort=list(recomendacao["rotulo"].unique()),
            scale=alt.Scale(paddingInner=0.35),
            axis=alt.Axis(
                labelAngle=0,
                labelExpr="split(datum.label, ' ')",
            ),
        ),
        xOffset=alt.XOffset(
            "praia:N",
            sort=list(PRAIAS.values()),
            scale=alt.Scale(paddingInner=0.12),
        ),
        y=alt.Y(
            "indicador_surf:Q",
            title="Nota (0 a 10)",
            scale=alt.Scale(domain=[0, 10]),
        ),
        color=cor_praia(),
        tooltip=[
            alt.Tooltip("praia:N", title="Praia"),
            alt.Tooltip("rotulo:N", title="Dia"),
            alt.Tooltip("horario:N", title="Horário"),
            alt.Tooltip("indicador_surf:Q", title="Nota", format=".1f"),
            alt.Tooltip("altura_onda_surf:Q", title="Altura (m)", format=".2f"),
            alt.Tooltip("vento_kmh:Q", title="Vento (km/h)", format=".0f"),
        ],
    ).properties(height=300)

    st.altair_chart(grafico, width="stretch")


def mostrar_dia(previsao, recomendacao):
    st.subheader("Hora a hora")

    dias = sorted(recomendacao["dia"].unique())
    melhor_dia = recomendacao.loc[recomendacao["indicador_surf"].idxmax(), "dia"]

    coluna_dia, coluna_medida = st.columns([1, 2])
    dia = coluna_dia.selectbox(
        "Dia",
        dias,
        index=dias.index(melhor_dia),
        format_func=rotulo_dia,
    )
    medida = coluna_medida.segmented_control(
        "Medida",
        list(MEDIDAS),
        default="Nota",
        required=True,
    )
    campo, titulo, formato = MEDIDAS[medida]

    horas = previsao[
        (previsao["dia"] == dia) & previsao["hora"].between(5, 17)
    ]

    base = alt.Chart(horas).encode(
        x=alt.X(
            "hora:Q",
            title="Hora",
            scale=alt.Scale(domain=[5, 17]),
            axis=alt.Axis(tickCount=13, format="d", grid=False),
        ),
        y=alt.Y(
            f"{campo}:Q",
            title=titulo,
            scale=(
                alt.Scale(domain=[0, 10])
                if medida == "Nota"
                else alt.Scale(zero=True)
            ),
        ),
    )

    if medida == "Vento":
        # As três praias recebem o mesmo vento do modelo.
        if horas.groupby("hora")[campo].nunique().max() == 1:
            st.caption("O modelo prevê o mesmo vento para as três praias.")
            base = base.transform_filter("datum.id_pico == 'maracaipe'")
            cor = alt.value(CORES[st.context.theme.type or "light"][0])
            praia = []
        else:
            cor, praia = cor_praia(), [alt.Tooltip("praia:N", title="Praia")]
    else:
        cor, praia = cor_praia(), [alt.Tooltip("praia:N", title="Praia")]

    dica = praia + [
        alt.Tooltip("hora:Q", title="Hora"),
        alt.Tooltip(f"{campo}:Q", title=titulo, format=formato),
    ]
    grafico = (
        base.mark_line(strokeWidth=2).encode(color=cor)
        + base.mark_point(size=70, filled=True, opacity=1).encode(
            color=cor,
            tooltip=dica,
        )
    ).properties(height=300)

    st.altair_chart(grafico, width="stretch")

    with st.expander("Ver os números em tabela"):
        st.dataframe(
            horas.sort_values(["hora", "praia"])[[
                "hora", "praia", "indicador_surf", "altura_onda_surf",
                "periodo_onda", "vento_kmh", "tipo_vento", "intensidade_vento",
            ]],
            hide_index=True,
            column_config={
                "hora": st.column_config.NumberColumn("Hora", format="%dh"),
                "praia": "Praia",
                "indicador_surf": st.column_config.NumberColumn(
                    "Nota", format="%.1f"
                ),
                "altura_onda_surf": st.column_config.NumberColumn(
                    "Altura (m)", format="%.2f"
                ),
                "periodo_onda": st.column_config.NumberColumn(
                    "Período (s)", format="%.1f"
                ),
                "vento_kmh": st.column_config.NumberColumn(
                    "Vento (km/h)", format="%.0f"
                ),
                "tipo_vento": "Tipo de vento",
                "intensidade_vento": "Intensidade",
            },
        )


def main():
    st.set_page_config(page_title="Surf Analytics", page_icon="🌊")
    st.title("Surf em Pernambuco")

    try:
        previsao, recomendacao = carregar()
    except OSError:
        st.error("A previsão ainda não está disponível. Tente mais tarde.")
        st.stop()

    coleta = recomendacao["data_hora_execucao"].max()
    st.caption(
        f"Próximos 7 dias. Previsão coletada em {coleta.tz_convert(FUSO):%d/%m/%Y às %H:%M}. "
        "Nota para surfistas intermediários a avançados."
    )

    if pd.Timestamp.now(tz="UTC") - coleta > pd.Timedelta(hours=36):
        st.warning("A previsão está desatualizada: a última rodada não chegou.")

    mostrar_destaque(recomendacao)
    mostrar_semana(recomendacao)
    mostrar_dia(previsao, recomendacao)

    st.caption(
        "Nota experimental, calculada com altura, período e vento. Não considera "
        "maré, correntes nem a segurança do local. Dados: Stormglass."
    )


if __name__ == "__main__":
    main()
