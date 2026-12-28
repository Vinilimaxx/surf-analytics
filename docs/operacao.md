# Operação

[Voltar ao README](../README.md)

## Configuração do ambiente

### Pré-requisitos

- Python 3.12 ou superior.
- Docker.
- Docker Compose.
- Git.

### 1. Configurar variáveis de ambiente

Criar um arquivo `.env` na raiz do projeto utilizando o `.env.example` como referência.

Adicionar a chave da API:

```env
STORMGLASS_API_KEY=sua_chave_api
```

A chave de autenticação não deve ser versionada no Git.

### 2. Construir a imagem Docker

```bash
docker compose build
```

### 3. Verificar o ambiente

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python --version
```

## Execução do pipeline

### Rodada diária

O pipeline foi feito para rodar uma vez por dia. Cada rodada busca a previsão de novo, porque ela muda conforme a data se aproxima. São 9 dias inteiros, a partir do dia da coleta, para haver sempre 7 dias completos à frente. A recomendação usa sempre a rodada mais recente, e as anteriores são preservadas.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.pipeline
```

O comando executa coleta, SOT, SPEC, verificação de qualidade, recomendação e publicação. Se uma etapa falhar, as seguintes não rodam e a previsão publicada antes é mantida. O registro fica em `data/logs/`.

Para reprocessar a última coleta sem gastar chamadas da API, acrescente `--sem-coleta`.

### Agendamento no GitHub Actions

O workflow `.github/workflows/rodada_diaria.yml` executa a rodada todos os dias às 21h17, no horário de Pernambuco. O GitHub pode atrasar o início em várias horas, e o horário noturno dá folga para a previsão ficar pronta antes do amanhecer.

| Configuração | Onde | Valor |
|---|---|---|
| `STORMGLASS_API_KEY` | *Settings → Secrets and variables → Actions → Secrets* | Chave da API |
| `RODADA_DIARIA` | *Settings → Secrets and variables → Actions → Variables* | `ativado` ou `desativado` |

Sem a variável, o agendamento fica desativado. O botão *Run workflow*, na aba *Actions*, funciona nos dois casos.

A recomendação aparece na página de cada execução. A SPEC e os logs ficam disponíveis por 3 dias como artefato e depois são apagados pelo GitHub. Cada rodada é independente, porque busca todos os dias novamente.

### Dashboard

O dashboard em Streamlit ocupa a largura da tela e tem filtros de data e de praia no topo. Ele mostra o melhor local e horário, os empates técnicos, a nota por dia e praia, o mapa de horários, a lista das melhores sessões e a evolução da onda, do período, do vento e da chuva.

```bash
docker compose up dashboard
```

Depois, abra <http://localhost:8501>. Ele lê a branch `dados` deste repositório, que o GitHub Actions substitui a cada rodada. A página aberta busca dados novos a cada 15 minutos.

Filtros iniciais, nomes e cores das praias, gráficos e colunas das tabelas ficam em `dashboards/configuracao.toml`. Para usar os arquivos gerados neste computador, troque `origem` para `"locais"` nesse arquivo.

### Etapas individuais

Os processos são executados individualmente pelo Docker Compose.

### 1. Ingestão — Stormglass

Coleta as previsões e armazena os dados brutos na SOR.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.ingestao.coletar_previsao
```

### 2. Transformação — SOR para SOT

Padroniza os dados brutos, seleciona as fontes prioritárias e gera os arquivos Parquet.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.transformacao.transformacao_sot
```

### 3. Transformação — SOT para SPEC

Renomeia os campos para português, calcula a altura da onda de surf e consolida as fontes utilizadas.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.transformacao.transformacao_spec
```

### 4. Recomendação da semana

Compara os próximos 7 dias nas três praias e grava o resultado em `data/spec/recomendacao_semana/`.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.recomendacao.recomendar_semana
```

**Observação:** os comandos utilizam `MSYS_NO_PATHCONV=1` para evitar problemas de conversão de caminhos no Git Bash do Windows.

## Validação dos dados

As validações são realizadas utilizando DuckDB e consultas SQL diretamente nos arquivos Parquet.

### SOT

Verifica quantos registros vieram de cada fonte, por parâmetro.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.qualidade.validar_sot
```

### SPEC

Verifica:
- Quantidade de registros.
- Horários distintos.
- Valores nulos.
- Consolidação das fontes.
- Estrutura e tipos das colunas.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.qualidade.validar_spec
```

Os resultados são gravados em `data/validacao/`, fora do Git.

São validadas as coletas mais recentes de cada pico.

### Verificação que interrompe o pipeline

A rodada diária é interrompida se a última previsão tiver:

- um pico ausente ou misturado com outro;
- horários repetidos, faltando ou menos de 192 horas;
- valores nulos ou fora da faixa nos campos usados pela nota;
- mais de 24 horas desde a coleta.

### Testes

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m unittest discover -v -s tests -t . -p "test_*.py"
```

### Teste de conexão com a Stormglass

Confere a chave da API e gasta uma chamada da cota diária.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m scripts.testar_conexao_stormglass
```
