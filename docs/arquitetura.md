# Arquitetura e regras de negócio

[Voltar ao README](../README.md)

## Arquitetura de dados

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

## Regras de negócio do surf

A SPEC transforma informações meteorológicas em indicadores compreensíveis para os surfistas.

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
