import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pyarrow.parquet as pq
import requests

from src.ingestao import coletar_previsao
from src.picos import PICOS
from src.transformacao import transformacao_sot, transformacao_spec


ALTURAS = {"maracaipe": 1.0, "itapuama": 2.0, "cupe": 3.0}


class ClienteFalso:
    """Devolve uma altura de onda diferente para cada pico."""

    def __init__(self, pico_com_falha=None):
        self.pico_com_falha = pico_com_falha

    def get_forecast(self, latitude, longitude, params, start, end):
        pico = next(
            pico for pico in PICOS
            if (pico.latitude, pico.longitude) == (latitude, longitude)
        )

        if pico.id_pico == self.pico_com_falha:
            raise requests.ConnectionError("falha simulada")

        return {
            "hours": [{
                "time": "2026-12-26T09:00:00+00:00",
                "waveHeight": {"noaa": ALTURAS[pico.id_pico]},
            }],
            "meta": {"lat": latitude, "lng": longitude},
        }


class TestPicos(unittest.TestCase):

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.sor, self.sot, self.spec = (
            Path(pasta.name) / camada for camada in ("sor", "sot", "spec")
        )

        for modulo, nome, valor in (
            (coletar_previsao, "DATA_DIR", self.sor),
            (transformacao_sot, "SOR_DIR", self.sor),
            (transformacao_sot, "SOT_DIR", self.sot),
            (transformacao_spec, "SOT_DIR", self.sot),
            (transformacao_spec, "SPEC_DIR", self.spec),
        ):
            substituto = patch.object(modulo, nome, valor)
            substituto.start()
            self.addCleanup(substituto.stop)

    def coletar(self, cliente):
        with (
            patch.object(
                coletar_previsao, "StormglassClient", return_value=cliente
            ),
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            coletar_previsao.main()

    def test_picos_nao_se_misturam_ate_a_spec(self):
        self.coletar(ClienteFalso())

        with redirect_stdout(StringIO()):
            transformacao_sot.main()
            transformacao_spec.main()

        for id_pico, altura in ALTURAS.items():
            arquivos = list((self.spec / id_pico).rglob("*.parquet"))
            self.assertEqual(len(arquivos), 1)

            linhas = pq.ParquetFile(arquivos[0]).read().to_pylist()
            self.assertEqual(len(linhas), 1)
            self.assertEqual(linhas[0]["id_pico"], id_pico)
            self.assertEqual(linhas[0]["altura_onda"], altura)

    def test_falha_de_um_pico_nao_impede_os_demais(self):
        with self.assertRaises(SystemExit):
            self.coletar(ClienteFalso(pico_com_falha="maracaipe"))

        coletados = {pasta.name for pasta in self.sor.iterdir()}
        self.assertEqual(coletados, {"itapuama", "cupe"})

    def test_rejeita_json_coletado_em_outro_pico(self):
        arquivo = self.sor / "stormglass_20261226T090000Z.json"
        arquivo.parent.mkdir(parents=True)
        maracaipe = PICOS[0]
        arquivo.write_text(json.dumps({
            "hours": [{"time": "2026-12-26T09:00:00+00:00"}],
            "meta": {"lat": maracaipe.latitude, "lng": maracaipe.longitude},
        }), encoding="utf-8")

        with redirect_stdout(StringIO()), self.assertRaises(ValueError):
            transformacao_sot.transform_file(arquivo, "cupe")


if __name__ == "__main__":
    unittest.main()
