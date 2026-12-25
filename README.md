# 🌊 Surf Analytics

Pipeline de dados que coleta previsões do mar para Pernambuco, organiza os dados em camadas e estima a **altura da onda de surf**, com Python, Docker, Parquet, DuckDB e SQL.

A altura informada pelos modelos oceanográficos não é a que o surfista costuma ver nos sites de previsão. O projeto parte do dado bruto da API e aplica uma regra de negócio documentada e testada para chegar a uma estimativa mais próxima dessa referência.

```mermaid
flowchart LR
    A[Stormglass API] --> B[SOR<br/>JSON original]
    B --> C[SOT<br/>Parquet padronizado]
    C --> D[SPEC<br/>altura da onda de surf]
    D -.-> E[Dashboard<br/>planejado]
```

**Resultado até aqui:** em Maracaípe, a estimativa ficou, em média, a 0,04 m da previsão do Surfguru, em 24 horários de 26 a 28/12/2026. Sem a regra, a diferença era de 0,39 m. O teste cobriu apenas mar pequeno; veja as [limitações](#considerações-sobre-as-regras).

**Situação:** em desenvolvimento. O pipeline atende três picos e roda por comandos manuais. Processamento do histórico, agendamento e dashboard são as próximas etapas.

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

Os seguintes campos estão planejados:

| Campo | Descrição | Status |
|---|---|---|
| `altura_onda_surf` | Estimativa da altura da onda de surf no pico. | Implementado (experimental) |
| `indicador_surf` | Indicador geral de qualidade das condições de surf, de 0 a 10. | Planejado |
| `tipo_vento` | Classificação do vento: terral, maral ou lateral. | Planejado |
| `intensidade_vento` | Classificação da intensidade: fraco, médio ou forte. | Planejado |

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

**Indicador de surf**

Será um indicador numérico de 0 a 10, considerando fatores como:
- Altura da onda.
- Período e direção da ondulação.
- Direção e intensidade do vento.

A fórmula e os pesos ainda serão definidos.

**Classificação do vento**

A classificação será feita utilizando termos populares entre os surfistas brasileiros:

| Campo | Valores |
|---|---|
| `tipo_vento` | `terral`, `maral`, `lateral` |
| `intensidade_vento` | `fraco`, `medio`, `forte` |

A classificação deverá considerar a orientação geográfica de cada praia.

As demais regras de negócio serão implementadas somente após estudo e validação.

---

## 🛠️ Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Desenvolvimento do pipeline de dados |
| Docker | Containerização do ambiente |
| Docker Compose | Orquestração dos serviços |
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
├── docker/
│   └── Dockerfile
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
│       └── regras_surf.py
│
├── tests/
│   ├── test_picos.py
│   ├── test_regras_surf.py
│   └── testar_conexao_stormglass.py
│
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

**Limitação atual:** a validação informa os problemas, mas ainda não interrompe o pipeline.

### Testes

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m unittest -v tests.test_picos tests.test_regras_surf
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
| Demais regras de negócio | Pendente |
| Construção dos indicadores | Pendente |
| Desenvolvimento dos dashboards | Pendente |

---

## 🗺️ Próximos passos

1. Processar o histórico de coletas sem duplicar dados.
2. Fazer a validação interromper o pipeline quando encontrar dados inválidos.
3. Ampliar os testes automatizados.
4. Agendar a coleta diária, com logs e aviso de falha.
5. Classificar a direção e a intensidade do vento.
6. Criar o indicador de qualidade do surf, de 0 a 10.
7. Construir o dashboard com os melhores horários por praia.
8. Validar a altura da onda de surf com mar maior e observação na praia.

---

**Surf Analytics** — Transformando previsões oceanográficas em informações relevantes para quem vive o surf.
