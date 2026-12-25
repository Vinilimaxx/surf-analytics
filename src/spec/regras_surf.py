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
