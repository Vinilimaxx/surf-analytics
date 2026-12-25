"""Cadastro dos picos de surf atendidos pelo pipeline."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Pico:
    id_pico: str
    nome: str
    latitude: float
    longitude: float

    # Direção do mar a partir da praia, em graus (0 = Norte), medida na
    # linha de costa do OpenStreetMap em um raio de 800 m.
    orientacao_mar: float

    # Ajuste da altura usado somente no indicador_surf, para comparar as
    # praias. Obtido na comparação com o Surfguru de 26 a 28/12/2026.
    fator_altura: float


# Cada pico consome uma chamada da API por coleta (limite de 10 por dia).
PICOS = (
    Pico("maracaipe", "Maracaípe", -8.52576, -35.00520, 93, 0.98),
    Pico("itapuama", "Itapuama", -8.29724, -34.95085, 74, 0.94),
    Pico("cupe", "Cupe", -8.47411, -34.99290, 117, 0.86),
)


def arquivos_mais_recentes(diretorio: Path, padrao: str) -> dict[str, Path]:
    """
    Retorna o arquivo mais recente de cada pico em uma camada.

    Os nomes contêm a data e a hora da coleta, então a ordem alfabética
    corresponde à ordem cronológica.
    """

    encontrados = {}

    for pico in PICOS:
        arquivos = list((diretorio / pico.id_pico).rglob(padrao))

        if arquivos:
            encontrados[pico.id_pico] = max(
                arquivos,
                key=lambda arquivo: arquivo.name,
            )

    if not encontrados:
        raise FileNotFoundError(
            f"Nenhum arquivo {padrao} encontrado em {diretorio}"
        )

    return encontrados
