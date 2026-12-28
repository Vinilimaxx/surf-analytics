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

**Resultado até aqui:** em Maracaípe, a estimativa ficou, em média, a 0,04 m da previsão do Surfguru, em 24 horários de 26 a 28/12/2026. Sem a regra, a diferença era de 0,39 m. O teste cobriu apenas mar pequeno; veja as [limitações](docs/arquitetura.md#considerações-sobre-as-regras).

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

## 🏗️ Como funciona

| Camada | Conteúdo | Formato |
|---|---|---|
| **SOR** | Resposta original da API, sem alterações | JSON |
| **SOT** | Dados padronizados, com a fonte de cada parâmetro | Parquet |
| **SPEC** | Nomes em português, altura da onda de surf, classificação do vento e nota de 0 a 10 | Parquet |

A partir da SPEC, o pipeline compara as praias e indica as melhores sessões de 3 horas dos próximos 7 dias. Uma verificação de qualidade interrompe a rodada quando a previsão tem problemas.

A nota é experimental e não considera maré, correntes nem a segurança do local. As fórmulas, os pesos e as limitações estão em [Arquitetura e regras de negócio](docs/arquitetura.md).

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
├── .github/workflows/     Rodada diária no GitHub Actions
├── .streamlit/            Tema do dashboard
├── dashboards/            Dashboard e sua configuração
├── data/                  Camadas SOR, SOT e SPEC (fora do Git)
├── docker/                Imagens do pipeline e do dashboard
├── docs/                  Arquitetura, operação e dicionário de dados
├── scripts/               Utilitários executados manualmente
├── sql/validacao/         Consultas de validação
├── src/
│   ├── pipeline.py        Executa todas as etapas em ordem
│   ├── picos.py           Cadastro das praias
│   ├── ingestao/          API para SOR
│   ├── transformacao/     SOR para SOT e SOT para SPEC
│   ├── qualidade/         Verificações e relatórios
│   └── recomendacao/      Regras do surf, melhores sessões e publicação
└── tests/                 Testes automatizados
```

---

## 🚀 Como executar

Com Docker e Git instalados, crie o arquivo `.env` a partir do `.env.example`, com a sua chave da Stormglass. Depois:

```bash
docker compose build
MSYS_NO_PATHCONV=1 docker compose run --rm ingestion python -m src.pipeline
docker compose up dashboard
```

O dashboard abre em <http://localhost:8501>. O agendamento, a configuração do dashboard, as etapas individuais e os testes estão em [Operação](docs/operacao.md).

---

## 📚 Documentação

- [Arquitetura e regras de negócio](docs/arquitetura.md)
- [Operação](docs/operacao.md)
- [Dicionário de dados da SPEC](docs/dicionario_dados.md)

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
