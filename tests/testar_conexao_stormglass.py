from stormglass import StormglassClient


def main():
    client = StormglassClient()

    latitude = -8.52576
    longitude = -35.00520

    params = [
        "waveHeight",
        "wavePeriod",
        "swellHeight",
        "swellPeriod",
        "windSpeed",
        "windDirection",
        "seaLevel",
    ]

    print("Consultando a API Stormglass...")

    forecast = client.get_forecast(
        latitude=latitude,
        longitude=longitude,
        params=params,
    )

    print("\nConexão realizada com sucesso!")
    print(f"Campos retornados: {list(forecast.keys())}")
    print(f"Quantidade de registros: {len(forecast.get('hours', []))}")

    if forecast.get("hours"):
        print("\nPrimeiro registro:")
        print(forecast["hours"][0])


if __name__ == "__main__":
    main()