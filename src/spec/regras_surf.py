"""Regras de negócio do surf aplicadas na camada SPEC."""

import math

import pyarrow as pa
import pyarrow.compute as pc


# Razão entre a altura média e a altura significativa das ondas em uma
# distribuição de Rayleigh: sqrt(2 * pi) / 4, aproximadamente 0,627.
FATOR_ALTURA_MEDIA = math.sqrt(2 * math.pi) / 4


def calcular_altura_onda_surf(altura_onda: pa.ChunkedArray) -> pa.ChunkedArray:
    """
    Estima a altura da onda de surf, em metros, a partir da altura
    significativa. Valores nulos permanecem nulos.

    Regra experimental: não considera fundo, maré nem orientação da praia.
    """

    return pc.multiply(altura_onda, FATOR_ALTURA_MEDIA)


# ============================================================
# VENTO
# ============================================================

# Limites da escala Beaufort, em m/s: até a força 2 o vento é fraco,
# e a partir da força 5 é forte.
VENTO_MEDIO = 3.4
VENTO_FORTE = 8.0


def classificar_tipo_vento(
    direcao_vento: float | None,
    orientacao_mar: float,
) -> str | None:
    """
    Compara a direção de onde vem o vento com a direção do mar na praia.
    O círculo é dividido em três faixas iguais, de 120 graus cada.
    """

    if direcao_vento is None:
        return None

    diferenca = abs((direcao_vento - orientacao_mar + 180) % 360 - 180)

    if diferenca <= 60:
        return "maral"

    if diferenca < 120:
        return "lateral"

    return "terral"


def classificar_intensidade_vento(velocidade: float | None) -> str | None:
    """Classifica a velocidade do vento, em m/s."""

    if velocidade is None:
        return None

    if velocidade < VENTO_MEDIO:
        return "fraco"

    if velocidade < VENTO_FORTE:
        return "medio"

    return "forte"


# ============================================================
# INDICADOR DE SURF
# ============================================================

# Escolhas do projeto para o surfista intermediário a avançado.
PESO_ALTURA = 0.50
PESO_PERIODO = 0.25
PESO_VENTO = 0.25

# Velocidade, em m/s, a partir da qual o vento zera a sua parte da nota.
VENTO_LIMITE = {"maral": 8.0, "lateral": 11.0, "terral": 14.0}


def _proporcao(valor: float, inicio: float, fim: float) -> float:
    """Converte o valor para a escala de 0 (inicio) a 1 (fim)."""

    return min(max((valor - inicio) / (fim - inicio), 0.0), 1.0)


def calcular_indicador_surf(
    altura_onda_surf: float | None,
    periodo_onda: float | None,
    velocidade_vento: float | None,
    tipo_vento: str | None,
    fator_altura: float = 1.0,
) -> float | None:
    """
    Nota experimental de 0 a 10 para surfistas intermediários a avançados.

    Altura: ideal de 1,0 a 2,5 m; zera abaixo de 0,3 m e acima de 4,0 m.
    Período: cresce de 5 s a 12 s.
    Vento: quanto mais fraco, melhor; o maral é o mais penalizado.
    """

    if None in (altura_onda_surf, periodo_onda, velocidade_vento, tipo_vento):
        return None

    altura = altura_onda_surf * fator_altura

    nota_altura = min(
        _proporcao(altura, 0.3, 1.0),
        _proporcao(altura, 4.0, 2.5),
    )
    nota_periodo = _proporcao(periodo_onda, 5.0, 12.0)
    nota_vento = _proporcao(velocidade_vento, VENTO_LIMITE[tipo_vento], 0.0)

    return round(
        10 * (
            PESO_ALTURA * nota_altura
            + PESO_PERIODO * nota_periodo
            + PESO_VENTO * nota_vento
        ),
        2,
    )
