import unittest
from datetime import datetime, timedelta, timezone

from src.ingestao.coletar_previsao import calcular_janela
from src.pipeline import executar
from src.qualidade.verificar_previsao import verificar_registros


AGORA = datetime(2026, 12, 25, 20, tzinfo=timezone.utc)


def previsao():
    return [
        {
            "id_pico": "cupe",
            "data_hora_previsao": AGORA + timedelta(hours=hora),
            "data_hora_execucao": AGORA,
            "altura_onda": 1.0,
            "periodo_onda": 7.0,
            "velocidade_vento": 4.0,
            "direcao_vento": 90.0,
            "indicador_surf": 5.0,
        }
        for hora in range(9 * 24)
    ]


class TestQualidade(unittest.TestCase):

    def verificar(self, registros, agora=AGORA):
        return " ".join(verificar_registros("cupe", registros, agora))

    def test_aprova_previsao_completa(self):
        self.assertEqual(self.verificar(previsao()), "")

    def test_reprova_dados_ruins(self):
        nulo, absurdo, repetido, outro = (previsao() for _ in range(4))
        nulo[3]["altura_onda"] = None
        absurdo[3]["altura_onda"] = 99.0
        repetido.append(repetido[0])
        outro[3]["id_pico"] = "itapuama"
        lacuna = previsao()
        del lacuna[50]

        self.assertIn("nulos", self.verificar(nulo))
        self.assertIn("fora da faixa", self.verificar(absurdo))
        self.assertIn("repetidos", self.verificar(repetido))
        self.assertIn("outro pico", self.verificar(outro))
        self.assertIn("sequência", self.verificar(lacuna))
        self.assertIn("ao menos", self.verificar(previsao()[:100]))
        self.assertIn(
            "24 horas",
            self.verificar(previsao(), AGORA + timedelta(hours=25)),
        )
        self.assertIn("nenhum", self.verificar([]))


class TestJanela(unittest.TestCase):

    def test_janela_tem_nove_dias_locais_inteiros(self):
        # 0h17 em UTC ainda é o dia anterior em Pernambuco.
        inicio, fim = calcular_janela(
            datetime(2026, 12, 29, 0, 17, tzinfo=timezone.utc)
        )

        self.assertEqual(inicio, datetime(2026, 12, 28, 3, tzinfo=timezone.utc))
        self.assertEqual(fim - inicio, timedelta(hours=9 * 24 - 1))


class TestPipeline(unittest.TestCase):

    def test_falha_interrompe_as_etapas_seguintes(self):
        executadas = []

        def falhar():
            raise SystemExit("falha simulada")

        with self.assertLogs(level="ERROR"):
            sucesso = executar((
                ("primeira", lambda: executadas.append("primeira")),
                ("segunda", falhar),
                ("terceira", lambda: executadas.append("terceira")),
            ))

        self.assertFalse(sucesso)
        self.assertEqual(executadas, ["primeira"])


if __name__ == "__main__":
    unittest.main()
