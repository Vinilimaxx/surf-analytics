"""Confere a chave e a conexão com a Stormglass. Gasta 1 chamada da API."""

from datetime import datetime, timedelta, timezone

from src.ingestao.cliente_stormglass import StormglassClient
from src.picos import PICOS


def main():
    pico = PICOS[0]
    inicio = datetime.now(timezone.utc)
    fim = inicio + timedelta(hours=1)

    print(f"Consultando a API Stormglass em {pico.nome}...")

    previsao = StormglassClient().get_forecast(
        latitude=pico.latitude,
        longitude=pico.longitude,
        params=["waveHeight", "wavePeriod", "windSpeed"],
        start=inicio.strftime("%Y-%m-%dT%H:%M:%S"),
        end=fim.strftime("%Y-%m-%dT%H:%M:%S"),
    )

    cota = previsao.get("meta", {})

    print("Conexão realizada com sucesso!")
    print(f"Registros: {len(previsao.get('hours', []))}")
    print(
        f"Chamadas hoje: {cota.get('requestCount')} "
        f"de {cota.get('dailyQuota')}"
    )


if __name__ == "__main__":
    main()
