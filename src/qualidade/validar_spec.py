import duckdb
from pathlib import Path
from datetime import datetime, timezone

from src.picos import arquivos_mais_recentes


ARQUIVO_SQL = Path("/app/sql/validacao/validar_spec.sql")
ARQUIVO_TXT = Path("/app/data/validacao/validacao_spec.txt")

DATA_DIR = Path("/app/data/spec/stormglass")

# Valida a coleta mais recente de cada pico.
arquivos = arquivos_mais_recentes(DATA_DIR, "stormglass_*.parquet")
lista_arquivos = str([str(arquivo) for arquivo in arquivos.values()])

con = duckdb.connect()

conteudo = ARQUIVO_SQL.read_text(encoding="utf-8").replace(
    "{arquivos}",
    lista_arquivos,
)

consultas = [
    consulta.strip()
    for consulta in conteudo.split(";")
    if consulta.strip()
]

ARQUIVO_TXT.parent.mkdir(parents=True, exist_ok=True)

with ARQUIVO_TXT.open("w", encoding="utf-8") as file:

    file.write("SURF ANALYTICS - VALIDACAO DA SPEC\n")
    file.write(f"Execucao UTC: {datetime.now(timezone.utc)}\n")
    file.write("=" * 70 + "\n")

    for i, consulta in enumerate(consultas, start=1):

        resultado = con.execute(consulta)

        file.write(f"\nVALIDACAO {i}\n")
        file.write("-" * 70 + "\n")

        colunas = [coluna[0] for coluna in resultado.description]
        linhas = resultado.fetchall()

        file.write(" | ".join(colunas) + "\n")

        for linha in linhas:
            file.write(" | ".join(str(valor) for valor in linha) + "\n")

        file.write("\n")

con.close()

print("Validacao da SPEC concluida!")
print(f"Relatorio: {ARQUIVO_TXT}")
