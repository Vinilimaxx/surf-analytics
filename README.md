# 🌊 Surf Analytics

Pipeline de dados que coleta previsões do mar para Pernambuco, organiza os dados em camadas e estima a **altura da onda de surf**, com Python, Docker, Parquet, DuckDB e SQL.

A altura informada pelos modelos oceanográficos não é a que o surfista costuma ver nos sites de previsão. O projeto parte do dado bruto da API e aplica uma regra de negócio documentada e testada para chegar a uma estimativa mais próxima dessa referência.

```mermaid
flowchart LR
    A[Stormglass API] --> B[SOR<br/>JSON original]
    B --> C[SOT<br/>Parquet padronizado]
    C --> D[SPEC<br/>altura da onda de surf]
    D --> E[Dashboard<br/>Streamlit]
```

**Resultado até aqui:** em Maracaípe, a estimativa ficou, em média, a 0,04 m da previsão do Surfguru, em 24 horários de 26 a 28/12/2026. Sem a regra, a diferença era de 0,39 m. O teste cobriu apenas mar pequeno; veja as [limitações](#considerações-sobre-as-regras).

**Situação:** em desenvolvimento. O pipeline atende três picos. A cada coleta, indica o melhor dia e a melhor praia da semana. A rodada diária é agendada no GitHub Actions, e o resultado aparece em um dashboard.

---

## 🎯 Objetivos do projeto

- Coletar previsões meteorológicas e oceanográficas por meio de APIs.
- Construir um pipeline de dados organizado em camadas.
- Padronizar e consolidar informações de diferentes fontes meteorológicas.
- Desenvolver regras de negócio para avaliar as condições de surf.
- Identificar os melhores dias e horários para surfar.
- Construir análises comparativas entre diferentes praias.
- Desenvolver dashboards com indicadores relevantes para surfistas.

## 🏄 Escopo inicial

O projeto começa com a análise de condições de surf no litoral sul de Pernambuco.

**Picos atendidos:**

| `id_pico` | Praia | Município | Latitude | Longitude |
|---|---|---|---|---|
| `maracaipe` | Maracaípe | Ipojuca | `-8.52576` | `-35.00520` |
| `itapuama` | Itapuama | Cabo de Santo Agostinho | `-8.29724` | `-34.95085` |
| `cupe` | Cupe | Ipojuca | `-8.47411` | `-34.99290` |

O cadastro fica em `src/picos.py`. Cada pico usa uma chamada da API por coleta, dentro do limite de 10 por dia.

**Fonte de dados inicial:** Stormglass.

**Horizonte de previsão:** próximos 7 dias, com dados em frequência horária.

Os arquivos de cada camada são separados por pico, em `data/<camada>/stormglass/<id_pico>/AAAA/MM/DD/`.

---

## 🏗️ Arquitetura de dados

O projeto utiliza uma arquitetura organizada em três camadas: SOR, SOT e SPEC.

### 1. SOR — Source of Record

Camada responsável por armazenar os dados brutos recebidos das fontes externas.

**Características:**
- Preserva o JSON original retornado pela API.
- Mantém os dados de todas as fontes meteorológicas disponíveis.
- Não aplica transformações ou regras de negócio.
- Organiza os arquivos por pico e por data de execução da coleta.

Formato: JSON.

Diretório: `data/sor/`

### 2. SOT — Source of Truth

Camada responsável pela padronização e consolidação dos dados brutos.

**Características:**
- Converte os dados JSON em Parquet.
- Padroniza os nomes dos campos.
- Seleciona a fonte prioritária para cada parâmetro.
- Aplica regras de fallback quando a fonte principal não está disponível.
- Mantém a rastreabilidade individual da fonte utilizada em cada parâmetro.
- Preserva os horários de previsão e execução em UTC.

Formato: Parquet.

Diretório: `data/sot/`

**Prioridade das fontes:**

| Parâmetro | Fonte prioritária | Fallback |
|---|---|---|
| Altura da onda | NOAA | SG |
| Direção da onda | NOAA | SG |
| Período da onda | NOAA | SG |
| Altura da ondulação | NOAA | SG |
| Direção da ondulação | NOAA | SG |
| Período da ondulação | NOAA | SG |
| Velocidade do vento | NOAA | SG |
| Direção do vento | NOAA | SG |
| Rajada de vento | NOAA | SG |
| Nível do mar | NOAA | Meto |
| Temperatura da água | NOAA | Meto |
| Precipitação | NOAA | SG |

Quando nenhuma das fontes prioritária e alternativa estiver disponível, o campo recebe valor nulo.

### 3. SPEC — Specification / Analytics

Camada responsável por preparar os dados para análises e aplicação das regras de negócio do domínio do surf.

**Características atuais:**
- Renomeia os campos para português.
- Consolida as fontes utilizadas em uma única coluna.
- Preserva os valores e as unidades dos dados meteorológicos.
- Mantém os horários de previsão e execução em UTC.
- Calcula a altura estimada da onda de surf (`altura_onda_surf`).

Formato: Parquet.

Diretório: `data/spec/`

**Organização das fontes:**

A SPEC utiliza uma única coluna chamada `fontes`, contendo as fontes distintas utilizadas em cada registro.

Exemplos:
- `noaa`
- `noaa, meto`

A rastreabilidade individual por parâmetro permanece na SOT.

---

## 📊 Regras de negócio do surf

A SPEC será responsável por transformar informações meteorológicas em indicadores compreensíveis para os surfistas.

Os campos calculados pelo projeto são:

| Campo | Descrição | Status |
|---|---|---|
| `altura_onda_surf` | Estimativa da altura da onda de surf no pico. | Implementado (experimental) |
| `indicador_surf` | Indicador geral de qualidade das condições de surf, de 0 a 10. | Implementado (experimental) |
| `tipo_vento` | Classificação do vento: terral, maral ou lateral. | Implementado |
| `intensidade_vento` | Classificação da intensidade: fraco, médio ou forte. | Implementado |

### Considerações sobre as regras

**Altura da onda de surf**

A altura meteorológica da onda não representa necessariamente a altura observada na arrebentação do pico.

A primeira versão da regra usa a altura média das ondas, obtida da altura significativa pela distribuição de Rayleigh:

`altura_onda_surf = altura_onda × √(2π) / 4 ≈ 0,627 × altura_onda`

A fórmula foi comparada com a previsão do Surfguru para 26 a 28/12/2026, em 24 horários por praia:

| Praia | Erro médio | Maior erro |
|---|---|---|
| Maracaípe | 0,04 m | 0,08 m |
| Itapuama | 0,04 m | 0,12 m |
| Cupe | 0,10 m | 0,20 m |

**Limitações:** a regra é experimental. O teste cobriu apenas mar pequeno (0,5 a 0,8 m, período de 6 a 7 s) e comparou duas previsões, não a altura observada na praia. A fórmula não considera fundo, maré nem orientação da praia, e superestima a altura em Cupe.

**Classificação do vento**

| Campo | Regra |
|---|---|
| `tipo_vento` | `maral` até 60° da direção do mar, `lateral` entre 60° e 120°, `terral` a partir de 120° |
| `intensidade_vento` | `fraco` abaixo de 3,4 m/s, `medio` até 8,0 m/s, `forte` a partir daí (escala Beaufort) |

A direção do mar em cada praia foi medida na linha de costa do OpenStreetMap: Maracaípe 93°, Itapuama 74° e Cupe 117°.

**Indicador de surf**

`indicador_surf` é uma nota de 0 a 10 para surfistas de nível intermediário a avançado:

| Fator | Peso | Regra |
|---|---|---|
| Altura | 50% | Nota máxima de 1,0 a 2,5 m; zero até 0,3 m e a partir de 4,0 m |
| Período | 25% | Cresce de 5 s até 12 s |
| Vento | 25% | Quanto mais fraco, melhor; zera em 8 m/s (maral), 11 m/s (lateral) ou 14 m/s (terral) |

Os pesos e limites são escolhas do projeto, ainda sem validação com surfistas. Para comparar as praias, a nota aplica à altura um fator por pico (Maracaípe 0,98, Itapuama 0,94 e Cupe 0,86), obtido na comparação com o Surfguru. O campo `altura_onda_surf` não é alterado.

**Recomendação da semana**

Para cada praia e dia, o pipeline encontra as 3 horas seguidas de maior nota, entre 5h e 17h. Depois indica o melhor dia e a melhor praia. Diferenças menores que 0,5 ponto são tratadas como empate técnico.

**Limitações:** a nota não considera maré, correntes, direção da ondulação, bancos de areia nem segurança do local.

---

## 🛠️ Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Desenvolvimento do pipeline de dados |
| Docker | Containerização do ambiente |
| Docker Compose | Execução do ambiente |
| GitHub Actions | Agendamento da rodada diária |
| Streamlit e Altair | Dashboard |
| Stormglass API | Coleta de previsões meteorológicas e oceanográficas |
| PyArrow | Leitura, transformação e gravação de Parquet |
| DuckDB | Consultas SQL diretamente nos arquivos Parquet |
| SQL | Validações e análises de dados |
| Git e GitHub | Versionamento do projeto |

---

## 📁 Estrutura do projeto

```text
surf-analytics/
│
├── data/
│   ├── sor/
│   │   └── stormglass/
│   ├── sot/
│   │   └── stormglass/
│   └── spec/
│       └── stormglass/
│
├── docs/
│   └── spec/
│       └── dicionario_dados.md
│
├── dashboards/
│   ├── app.py
│   └── requirements.txt
│
├── docker/
│   ├── Dockerfile
│   └── Dockerfile.dashboard
│
├── sql/
│   └── validation/
│       ├── validate_sot.sql
│       ├── validate_spec.sql
│       ├── validation_result.txt
│       └── validation_spec_result.txt
│
├── src/
│   ├── picos.py
│   ├── pipeline.py
│   ├── qualidade.py
│   ├── ingestao/
│   │   ├── cliente_stormglass.py
│   │   └── coletar_previsao.py
│   │
│   ├── transformacao/
│   │   ├── transformacao_sot.py
│   │   ├── transformacao_spec.py
│   │   ├── validar_sot.py
│   │   └── validar_spec.py
│   │
│   └── spec/
│       ├── publicar_previsao.py
│       ├── recomendar_semana.py
│       └── regras_surf.py
│
├── tests/
│   ├── test_indicador_surf.py
│   ├── test_picos.py
│   ├── test_pipeline.py
│   ├── test_regras_surf.py
│   └── testar_conexao_stormglass.py
│
├── .github/
│   └── workflows/
│       └── rodada_diaria.yml
├── .env.example
├── .gitignore
├── compose.yaml
├── requirements.txt
└── README.md
```

---

## ⚙️ Configuração do ambiente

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

---

## 🚀 Execução do pipeline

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
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.spec.recomendar_semana
```

**Observação:** os comandos utilizam `MSYS_NO_PATHCONV=1` para evitar problemas de conversão de caminhos no Git Bash do Windows.

---

## 🔎 Validação dos dados

As validações são realizadas utilizando DuckDB e consultas SQL diretamente nos arquivos Parquet.

### SOT

Verifica quantos registros vieram de cada fonte, por parâmetro.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.transformacao.validar_sot
```

### SPEC

Verifica:
- Quantidade de registros.
- Horários distintos.
- Valores nulos.
- Consolidação das fontes.
- Estrutura e tipos das colunas.

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.transformacao.validar_spec
```

Os resultados são exportados em arquivos TXT para facilitar a análise.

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

---

## 📚 Documentação

O dicionário de dados da camada SPEC está disponível em:

`docs/spec/dicionario_dados.md`

Esse documento descreve os campos, seus significados, tipos e respectivas unidades de medida.

---

## 📌 Status do projeto

| Etapa | Status |
|---|---|
| Estrutura inicial do projeto | Concluída |
| Configuração Docker | Concluída |
| Integração com Stormglass | Implementada |
| Ingestão de dados na SOR | Implementada |
| Transformação SOR → SOT | Implementada |
| Validação da SOT | Concluída |
| Transformação SOT → SPEC | Implementada |
| Validação da SPEC | Concluída |
| Dicionário de dados | Documentado |
| Altura da onda de surf | Implementada (experimental) |
| Vento, nota de 0 a 10 e recomendação da semana | Implementados (experimental) |
| Dashboard | Implementado |

---

## 🗺️ Próximos passos

1. Ampliar os testes automatizados e executá-los a cada envio.
2. Validar a altura e a nota com mar maior e observação na praia.

---

**Surf Analytics** — Transformando previsões oceanográficas em informações relevantes para quem vive o surf.
