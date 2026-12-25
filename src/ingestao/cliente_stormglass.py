import os

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util import Retry


load_dotenv()


class StormglassClient:
    BASE_URL = "https://api.stormglass.io/v2/weather/point"

    def __init__(self):
        self.api_key = os.getenv("STORMGLASS_API_KEY")

        if not self.api_key:
            raise ValueError(
                "A variável STORMGLASS_API_KEY não foi configurada."
            )

        self.headers = {
            "Authorization": self.api_key
        }

        # Repete a chamada até 2 vezes em falhas temporárias do servidor.
        self.session = requests.Session()
        self.session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=2,
                    backoff_factor=2,
                    status_forcelist=(500, 502, 503, 504),
                )
            ),
        )

    def get_forecast(
        self,
        latitude,
        longitude,
        params,
        start,
        end,
    ):
        response = self.session.get(
            self.BASE_URL,
            headers=self.headers,
            params={
                "lat": latitude,
                "lng": longitude,
                "params": ",".join(params),
                "start": start,
                "end": end,
            },
            timeout=30,
        )

        response.raise_for_status()

        return response.json()