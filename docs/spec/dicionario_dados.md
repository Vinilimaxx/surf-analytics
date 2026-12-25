# Surf Analytics — Dicionário de Dados da SPEC

**Camada:** SPEC  
**Origem:** camada SOT, alimentada pela API Stormglass  
**Formato físico:** Parquet  
**Granularidade:** um registro por horário de previsão, por execução de coleta e pico  
**Fuso horário dos timestamps:** UTC

## 1. Convenções

- Os nomes dos campos são escritos em português, usando `snake_case`, sem acentos e sem incluir unidades no nome.
- As unidades são documentadas neste dicionário, não nos nomes das colunas.
- Os valores meteorológicos são mantidos conforme selecionados na SOT; apenas `altura_onda_surf` é calculado na SPEC; esta transformação não faz conversão de unidades.
- `fontes` contém os identificadores das fontes distintas utilizadas no registro. A ordem segue a ordem em que as colunas de origem são percorridas durante a transformação. A coluna não preserva a relação entre cada fonte e cada parâmetro; para isso, consultar a SOT.

## 2. Campos da SPEC

| Campo | Tipo no Parquet | Unidade / formato | Descrição |
|---|---|---|---|
| `id_pico` | `VARCHAR` | `maracaipe`, `itapuama` ou `cupe` | Identificador do pico, conforme o cadastro em `src/picos.py`. |
| `data_hora_previsao` | `TIMESTAMP WITH TIME ZONE` | Data e hora em UTC | Data e hora às quais os valores meteorológicos se referem. |
| `data_hora_execucao` | `TIMESTAMP WITH TIME ZONE` | Data e hora em UTC | Momento em que a coleta que originou o arquivo foi executada. |
| `altura_onda` | `DOUBLE` | metros (m) | Altura significativa das ondas combinadas de vento e ondulação (*swell*), conforme o parâmetro `waveHeight` da API. Não representa, por si só, a altura estimada da onda surfável no pico. |
| `direcao_onda` | `DOUBLE` | graus (°) | Direção de proveniência das ondas combinadas. A referência de 0° corresponde ao Norte. |
| `periodo_onda` | `DOUBLE` | segundos (s) | Período das ondas combinadas de vento e ondulação. |
| `altura_ondulacao` | `DOUBLE` | metros (m) | Altura da ondulação (*swell*), conforme o parâmetro `swellHeight`. |
| `direcao_ondulacao` | `DOUBLE` | graus (°) | Direção de proveniência da ondulação. A referência de 0° corresponde ao Norte. |
| `periodo_ondulacao` | `DOUBLE` | segundos (s) | Período da ondulação (*swell*). |
| `velocidade_vento` | `DOUBLE` | metros por segundo (m/s) | Velocidade do vento a aproximadamente 10 metros acima do nível do mar, conforme o parâmetro `windSpeed`. |
| `direcao_vento` | `DOUBLE` | graus (°) | Direção de proveniência do vento. A referência de 0° corresponde ao Norte. |
| `rajada_vento` | `DOUBLE` | metros por segundo (m/s) | Velocidade da rajada de vento, conforme o parâmetro `gust`. |
| `nivel_do_mar` | `DOUBLE` | metros (m) | Nível do mar em relação ao nível médio do mar (*Mean Sea Level*), conforme o parâmetro `seaLevel`. |
| `temperatura_agua` | `DOUBLE` | graus Celsius (°C) | Temperatura da água, conforme o parâmetro `waterTemperature`. |
| `precipitacao` | `DOUBLE` | milímetros por hora (mm/h) | Taxa média de precipitação, conforme o parâmetro `precipitation` da API. Equivalente a kg/m²/h. |
| `altura_onda_surf` | `DOUBLE` | metros (m) | Estimativa experimental da altura da onda de surf: `altura_onda × √(2π) / 4` (≈ 0,627). Corresponde à altura média das ondas em uma distribuição de Rayleigh. Não considera fundo, maré nem orientação da praia. |
| `fontes` | `VARCHAR` | Identificadores textuais separados por vírgula | Lista das fontes distintas utilizadas nos parâmetros daquele registro, sem duplicidade. Exemplo: `noaa, meto`. |

## 3. Tipos e nulabilidade

A estrutura validada apresentou:

- `data_hora_previsao` e `data_hora_execucao`: `TIMESTAMP WITH TIME ZONE`;
- campos meteorológicos: `DOUBLE`;
- `id_pico` e `fontes`: `VARCHAR`.

Embora o Parquet permita valores nulos no schema (`nullable`), a validação executada em 25/12/2026 encontrou zero valores nulos nos 17 campos avaliados.

## 4. Campos de negócio planejados

Os campos abaixo foram discutidos para uma evolução futura. **Eles ainda não existem no Parquet atual e não devem ser tratados como campos disponíveis para consulta.**

| Campo planejado | Tipo esperado | Definição / valores previstos | Situação |
|---|---|---|---|
| `indicador_surf` | Numérico | Indicador geral da qualidade das condições de surf, de 0 a 10. | Fórmula, fatores e pesos ainda não definidos. |
| `tipo_vento` | Categórico | `terral`, `maral` ou `lateral`. | Classificação depende da orientação geográfica de cada pico. |
| `intensidade_vento` | Categórico | `fraco`, `medio` ou `forte`. | Limites entre categorias ainda não definidos. |

## 5. Observações sobre interpretação

1. `altura_onda` é a altura significativa de ondas combinadas informada pela fonte meteorológica. Não deve ser apresentada como altura de surf; para isso, usar `altura_onda_surf`, que é uma estimativa experimental.
2. `direcao_onda`, `direcao_ondulacao` e `direcao_vento` representam direções de onde o fenômeno vem (proveniência), não para onde se desloca.
3. `fontes` é um resumo das fontes por registro. A rastreabilidade detalhada por parâmetro é mantida na SOT.
4. A unidade de precipitação é documentada como mm/h conforme o schema de resposta da Stormglass consultado. Convém confirmar esse comportamento com a documentação oficial e uma amostra da resposta usada no pipeline antes de criar métricas dependentes de precipitação.

## 6. Referência técnica

A descrição dos parâmetros e unidades foi conferida no schema de resposta Weather Point da Stormglass, que documenta, entre outros, altura de onda em metros, período em segundos, vento em m/s, temperatura da água em °C, nível do mar em metros e precipitação média em kg/m²/h (equivalente a mm/h):

- [Stormglass — Weather Point Response schema (APIs.io)](https://apis.io/schemas/stormglass/stormglass-weather-point/)
- [Stormglass — documentação oficial da API](https://docs.stormglass.io/)
    