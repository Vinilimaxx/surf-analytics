import unittest
from datetime import datetime, timedelta, timezone

from src.recomendacao.recomendar_semana import recomendar
from src.recomendacao.regras_surf import (
    calcular_indicador_surf,
    classificar_intensidade_vento,
    classificar_tipo_vento,
)


def dia(id_pico, notas, data=26):
    inicio = datetime(2026, 12, data, 5 + 3, tzinfo=timezone.utc)

    return [
        {
            "id_pico": id_pico,
            "data_hora_previsao": inicio + timedelta(hours=hora),
            "data_hora_execucao": inicio,
            "indicador_surf": nota,
            "altura_onda_surf": 1.0,
            "periodo_onda": 8.0,
            "velocidade_vento": 4.0,
            "tipo_vento": "maral",
        }
        for hora, nota in enumerate(notas)
    ]


class TestVento(unittest.TestCase):

    def test_tipo_considera_a_orientacao_e_a_volta_do_circulo(self):
        self.assertEqual(classificar_tipo_vento(90, 93), "maral")
        self.assertEqual(classificar_tipo_vento(180, 93), "lateral")
        self.assertEqual(classificar_tipo_vento(270, 93), "terral")
        self.assertEqual(classificar_tipo_vento(350, 10), "maral")
        self.assertIsNone(classificar_tipo_vento(None, 93))

    def test_intensidade(self):
        self.assertEqual(classificar_intensidade_vento(3.3), "fraco")
        self.assertEqual(classificar_intensidade_vento(3.4), "medio")
        self.assertEqual(classificar_intensidade_vento(8.0), "forte")


class TestIndicador(unittest.TestCase):

    def test_limites_da_nota(self):
        self.assertEqual(calcular_indicador_surf(1.5, 12, 0, "terral"), 10)
        self.assertEqual(calcular_indicador_surf(0.2, 4, 10, "maral"), 0)
        self.assertEqual(calcular_indicador_surf(5.0, 4, 10, "maral"), 0)
        self.assertIsNone(calcular_indicador_surf(None, 12, 0, "terral"))

    def test_terral_vale_mais_que_maral(self):
        self.assertGreater(
            calcular_indicador_surf(1, 8, 5, "terral"),
            calcular_indicador_surf(1, 8, 5, "maral"),
        )


class TestRecomendacao(unittest.TestCase):

    def test_coleta_noturna_recomenda_sete_dias_seguintes(self):
        coleta = datetime(2026, 12, 21, 0, 17, tzinfo=timezone.utc)
        registros = [
            {**linha, "data_hora_execucao": coleta}
            for data in range(20, 29)
            for linha in dia("cupe", [9 if data in (20, 28) else 5] * 13, data)
        ]
        resumo = recomendar(registros)
        semana = [x["data"].day for x in resumo if x["melhor_da_semana"]]

        self.assertEqual([x["data"].day for x in resumo], list(range(21, 29)))
        self.assertEqual(semana, list(range(21, 28)))

    def test_escolhe_sessao_praia_e_trata_empate(self):
        manha = [8, 8, 8] + [2] * 10
        resumo = {
            linha["id_pico"]: linha
            for linha in recomendar(
                dia("maracaipe", manha)
                + dia("itapuama", [7.7] * 13)
                + dia("cupe", [5] * 13)
            )
        }

        self.assertEqual(resumo["maracaipe"]["hora_inicio"], 5)
        self.assertEqual(resumo["maracaipe"]["hora_fim"], 8)
        self.assertTrue(resumo["maracaipe"]["melhor_da_semana"])
        self.assertTrue(resumo["itapuama"]["melhor_praia_do_dia"])
        self.assertFalse(resumo["cupe"]["melhor_praia_do_dia"])

    def test_ignora_dia_incompleto(self):
        resumo = recomendar(
            dia("cupe", [5] * 13) + dia("cupe", [10] * 4, data=27)
        )

        self.assertEqual([linha["data"].day for linha in resumo], [26])


if __name__ == "__main__":
    unittest.main()
