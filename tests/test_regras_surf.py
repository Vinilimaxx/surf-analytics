import unittest

import pyarrow as pa

from src.recomendacao.regras_surf import calcular_altura_onda_surf


class TestAlturaOndaSurf(unittest.TestCase):

    def test_aplica_formula_e_preserva_nulos(self):
        entrada = pa.chunked_array([[0.0, 0.98, None]], type=pa.float64())

        resultado = calcular_altura_onda_surf(entrada).to_pylist()

        self.assertEqual(resultado[0], 0.0)
        self.assertAlmostEqual(resultado[1], 0.614, places=3)
        self.assertIsNone(resultado[2])


if __name__ == "__main__":
    unittest.main()
