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
SEMANA = "Semana toda"
MARGEM_EMPATE = 0.5
ALTURA_GRAFICO = 200

# A cor acompanha a praia em todos os gráficos.
PRAIAS = {"maracaipe": "Maracaípe", "itapuama": "Itapuama", "cupe": "Cupe"}
CORES = ["#257de0", "#f47230", "#00b894"]

# Do valor mais baixo, próximo do fundo da tela, ao mais alto.
ESCALA_NOTA = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]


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

    previsao["momento"] = local.dt.tz_localize(None)
    previsao["rotulo"] = previsao["dia"].map(rotulo_dia)
    recomendacao["rotulo"] = recomendacao["dia"].map(rotulo_dia)
    recomendacao["horario"] = (
        recomendacao["hora_inicio"].astype(str)
        + "h às "
        + recomendacao["hora_fim"].astype(str)
        + "h"
    )

    return previsao, recomendacao


def cor_praia():
    # A legenda é única e fica acima dos gráficos.
    return alt.Color(
        "praia:N",
        scale=alt.Scale(domain=list(PRAIAS.values()), range=CORES),
        legend=None,
    )


def mostrar_filtros(recomendacao):
    """Mostra os filtros no topo e devolve o dia e as praias escolhidos."""

    dias = sorted(recomendacao["dia"].unique())
    coluna_dia, coluna_praia = st.columns([5, 3])

    dia = coluna_dia.segmented_control(
        "Data",
        [SEMANA, *dias],
        default=SEMANA,
        required=True,
        format_func=lambda x: x if x == SEMANA else rotulo_dia(x),
    )
    praias = coluna_praia.pills(
        "Praias",
        list(PRAIAS.values()),
        default=list(PRAIAS.values()),
        selection_mode="multi",
    )

    return (None if dia == SEMANA else dia), (praias or list(PRAIAS.values()))


def mostrar_destaque(sessoes, previsao):
    """Mostra a melhor opção dentro dos filtros escolhidos."""

    ordenada = sessoes.sort_values("indicador_surf", ascending=False)
    melhor = ordenada.iloc[0]
    horas = previsao[
        (previsao["dia"] == melhor["dia"])
        & (previsao["id_pico"] == melhor["id_pico"])
        & (previsao["hora"] >= melhor["hora_inicio"])
        & (previsao["hora"] < melhor["hora_fim"])
    ]

    with st.container(border=True):
        colunas = st.columns([3.2, 1, 1, 1, 1.1, 1, 1])

        colunas[0].metric(
            "Melhor local e horário",
            f"{melhor['praia']}, {melhor['rotulo']}, {melhor['horario']}",
        )

        for coluna, (titulo, valor) in zip(colunas[1:], (
            ("Nota (0 a 10)", numero(melhor["indicador_surf"])),
            ("Onda", f"{numero(melhor['altura_onda_surf'], 2)} m"),
            ("Período", f"{numero(melhor['periodo_onda'])} s"),
            (
                f"Vento {melhor['tipo_vento']}",
                f"{numero(melhor['vento_kmh'], 0)} km/h",
            ),
            ("Água", f"{numero(horas['temperatura_agua'].mean(), 0)} °C"),
            ("Chuva (mm/h)", numero(horas["precipitacao"].mean())),
        )):
            coluna.metric(titulo, valor)

        empatadas = ordenada.iloc[1:]
        empatadas = empatadas[
            melhor["indicador_surf"] - empatadas["indicador_surf"]
            < MARGEM_EMPATE
        ]

        if not empatadas.empty:
            opcoes = "; ".join(
                f"{linha.praia}, {linha.rotulo}, {linha.horario} "
                f"({numero(linha.indicador_surf)})"
                for linha in empatadas.head(3).itertuples()
            )
            restantes = len(empatadas) - 3
            if restantes > 0:
                opcoes += f"; e mais {restantes}"

            st.markdown(
                f"**Empate técnico** (menos de 0,5 ponto de diferença): "
                f"{opcoes}."
            )


def mostrar_legenda(praias):
    itens = "".join(
        f'<span style="margin-right:1.2rem"><span style="display:inline-block;'
        f'width:.75rem;height:.75rem;border-radius:3px;background:{cor};'
        f'margin-right:.4rem"></span>{praia}</span>'
        for praia, cor in zip(PRAIAS.values(), CORES)
        if praia in praias
    )
    st.markdown(itens, unsafe_allow_html=True)


def grafico_semana(recomendacao, dia):
    """Nota por dia e praia; o dia filtrado fica em evidência."""

    dados = recomendacao.assign(
        evidencia=(recomendacao["dia"] == dia) if dia else True
    )

    return alt.Chart(dados).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X(
            "rotulo:N",
            title=None,
            sort=list(recomendacao.sort_values("dia")["rotulo"].unique()),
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
            title=None,
            scale=alt.Scale(domain=[0, 10]),
        ),
        color=cor_praia(),
        opacity=alt.condition("datum.evidencia", alt.value(1), alt.value(0.3)),
        tooltip=[
            alt.Tooltip("praia:N", title="Praia"),
            alt.Tooltip("rotulo:N", title="Dia"),
            alt.Tooltip("horario:N", title="Horário"),
            alt.Tooltip("indicador_surf:Q", title="Nota", format=".1f"),
            alt.Tooltip("altura_onda_surf:Q", title="Altura (m)", format=".2f"),
            alt.Tooltip("vento_kmh:Q", title="Vento (km/h)", format=".0f"),
        ],
    )


def grafico_mapa(horas, dia, limites):
    """Mapa de calor: hora por dia na semana, ou hora por praia em um dia."""

    if dia:
        dados, linha = horas, "praia"
        ordem = list(PRAIAS.values())
    else:
        # Em cada horário da semana, mostra a praia de maior nota.
        dados = horas.loc[
            horas.groupby("momento")["indicador_surf"].idxmax()
        ]
        linha = "rotulo"
        ordem = list(dados.sort_values("dia")["rotulo"].unique())

    return alt.Chart(dados).mark_rect(cornerRadius=3).encode(
        x=alt.X(
            "hora:O",
            title="Hora",
            scale=alt.Scale(padding=0.06),
            axis=alt.Axis(labelAngle=0),
        ),
        y=alt.Y(
            f"{linha}:N",
            title=None,
            sort=ordem,
            scale=alt.Scale(padding=0.08),
        ),
        color=alt.Color(
            "indicador_surf:Q",
            title="Nota",
            scale=alt.Scale(domain=limites, range=ESCALA_NOTA),
            legend=alt.Legend(gradientLength=130, tickCount=4),
        ),
        tooltip=[
            alt.Tooltip("rotulo:N", title="Dia"),
            alt.Tooltip("hora:O", title="Hora"),
            alt.Tooltip("praia:N", title="Praia"),
            alt.Tooltip("indicador_surf:Q", title="Nota", format=".1f"),
        ],
    )


def grafico_linha(dados, campo, titulo, formato, dia):
    """Evolução de uma medida, por hora do dia ou ao longo da semana."""

    iguais = (
        dados["praia"].nunique() > 1
        and dados.groupby("momento")[campo].nunique().max() == 1
    )

    if iguais:
        dados = dados.drop_duplicates("momento")
        cor = alt.value("#8a8a8a")
        dica = []
    else:
        cor = cor_praia()
        dica = [alt.Tooltip("praia:N", title="Praia")]

    if dia:
        x = alt.X(
            "hora:Q",
            title="Hora",
            scale=alt.Scale(domain=[5, 17]),
            axis=alt.Axis(tickCount=6, format="d", grid=False),
        )
    else:
        x = alt.X(
            "momento:T",
            title=None,
            axis=alt.Axis(format="%d/%m", tickCount="day", grid=False),
        )

    base = alt.Chart(dados).encode(
        x=x,
        y=alt.Y(f"{campo}:Q", title=None, scale=alt.Scale(zero=True)),
        color=cor,
        tooltip=dica + [
            alt.Tooltip("rotulo:N", title="Dia"),
            alt.Tooltip("hora:Q", title="Hora"),
            alt.Tooltip(f"{campo}:Q", title=titulo, format=formato),
        ],
    )

    # Os pontos invisíveis aumentam a área em que o detalhe aparece.
    grafico = base.mark_line(strokeWidth=2) + base.mark_point(
        size=70 if dia else 120,
        filled=True,
        opacity=1 if dia else 0,
    )

    return grafico, iguais


def mostrar_painel(coluna, titulo, legenda, grafico):
    with coluna.container(border=True):
        st.markdown(f"**{titulo}** :gray[:small[{legenda}]]")
        st.altair_chart(
            grafico.properties(height=ALTURA_GRAFICO),
            width="stretch",
        )


def mostrar_ranking(coluna, sessoes):
    with coluna.container(border=True):
        st.markdown("**Melhores sessões** :gray[:small[3 horas seguidas]]")
        st.dataframe(
            sessoes.sort_values("indicador_surf", ascending=False)[
                ["rotulo", "horario", "praia", "indicador_surf"]
            ],
            hide_index=True,
            height=ALTURA_GRAFICO,
            width="stretch",
            column_config={
                "rotulo": "Dia",
                "horario": "Horário",
                "praia": "Praia",
                "indicador_surf": st.column_config.ProgressColumn(
                    "Nota",
                    min_value=0,
                    max_value=10,
                    format="%.1f",
                ),
            },
        )


def mostrar_tabela(horas):
    with st.expander("Ver todos os números"):
        st.dataframe(
            horas.sort_values(["momento", "praia"])[[
                "rotulo", "hora", "praia", "indicador_surf",
                "altura_onda_surf", "periodo_onda", "vento_kmh",
                "tipo_vento", "intensidade_vento", "precipitacao",
                "temperatura_agua",
            ]],
            hide_index=True,
            width="stretch",
            column_config={
                "rotulo": "Dia",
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
                "precipitacao": st.column_config.NumberColumn(
                    "Chuva (mm/h)", format="%.2f"
                ),
                "temperatura_agua": st.column_config.NumberColumn(
                    "Água (°C)", format="%.1f"
                ),
            },
        )


def main():
    st.set_page_config(
        page_title="Surf Analytics",
        page_icon="🌊",
        layout="wide",
    )
    st.markdown(
        "<style>.stMainBlockContainer{padding:3.6rem 2rem 1rem}"
        ".stMainBlockContainer [data-testid=stVerticalBlock]{gap:.6rem}"
        "[data-testid=stMetricValue]{font-size:1.5rem}"
        "[data-testid=stMetricValue],[data-testid=stMetricValue] *"
        "{white-space:normal!important}</style>",
        unsafe_allow_html=True,
    )

    try:
        previsao, recomendacao = carregar()
    except OSError:
        st.error("A previsão ainda não está disponível. Tente mais tarde.")
        st.stop()

    coleta = recomendacao["data_hora_execucao"].max()

    st.subheader(
        "Surf em Pernambuco: próximos 7 dias "
        f":gray[:small[Coleta de {coleta.tz_convert(FUSO):%d/%m/%Y às %H:%M}. "
        "Nota para surfistas intermediários a avançados.]]",
        anchor=False,
    )

    if pd.Timestamp.now(tz="UTC") - coleta > pd.Timedelta(hours=36):
        st.warning("A previsão está desatualizada: a última rodada não chegou.")

    dia, praias = mostrar_filtros(recomendacao)

    # Só entram os dias completos, os mesmos da recomendação.
    previsao = previsao[previsao["dia"].isin(recomendacao["dia"])]
    com_luz = previsao["hora"].between(5, 16)
    limites = [
        previsao.loc[com_luz, "indicador_surf"].min(),
        previsao.loc[com_luz, "indicador_surf"].max(),
    ]

    previsao = previsao[previsao["praia"].isin(praias)]
    recomendacao = recomendacao[recomendacao["praia"].isin(praias)]
    sessoes = recomendacao[recomendacao["dia"] == dia] if dia else recomendacao
    horas = previsao[previsao["dia"] == dia] if dia else previsao
    horas_luz = horas[horas["hora"].between(5, 16)]

    mostrar_destaque(sessoes, previsao)
    mostrar_legenda(praias)

    primeira = st.columns(3)
    mostrar_painel(
        primeira[0],
        "Nota por dia e praia",
        "Melhor sessão de 3 horas de cada dia",
        grafico_semana(recomendacao, dia),
    )
    mostrar_painel(
        primeira[1],
        "Quando surfar",
        "Nota por hora e praia" if dia else "Nota da melhor praia em cada hora",
        grafico_mapa(horas_luz, dia, limites),
    )
    mostrar_ranking(primeira[2], sessoes)

    linhas = horas[horas["hora"].between(5, 17)] if dia else horas

    for coluna, (titulo, campo, unidade, formato) in zip(st.columns(4), (
        ("Altura da onda", "altura_onda_surf", "metros", ".2f"),
        ("Período", "periodo_onda", "segundos", ".1f"),
        ("Vento", "vento_kmh", "km/h", ".0f"),
        ("Chuva", "precipitacao", "mm/h", ".2f"),
    )):
        grafico, iguais = grafico_linha(linhas, campo, titulo, formato, dia)
        legenda = f"Em {unidade}"
        if iguais:
            legenda += "; igual nas praias escolhidas"
        mostrar_painel(coluna, titulo, legenda, grafico)

    mostrar_tabela(horas)

    st.caption(
        "Nota experimental, calculada com altura, período e vento. Não considera "
        "maré, correntes nem a segurança do local. Dados: Stormglass."
    )


if __name__ == "__main__":
    main()
