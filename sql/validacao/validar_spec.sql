-- =====================================================
-- 1. VOLUME E PERIODO DOS DADOS
-- =====================================================

SELECT
    id_pico,
    COUNT(*) AS total_registros,
    COUNT(DISTINCT data_hora_previsao) AS horarios_distintos,
    CAST(MIN(data_hora_previsao) AS VARCHAR) AS primeira_previsao,
    CAST(MAX(data_hora_previsao) AS VARCHAR) AS ultima_previsao
FROM read_parquet({arquivos})
GROUP BY id_pico
ORDER BY id_pico;


-- =====================================================
-- 2. VALIDACAO DE VALORES NULOS
-- =====================================================

SELECT
    COUNT(*) FILTER (WHERE id_pico IS NULL) AS id_pico_nulos,
    COUNT(*) FILTER (WHERE data_hora_previsao IS NULL) AS data_hora_previsao_nulos,
    COUNT(*) FILTER (WHERE data_hora_execucao IS NULL) AS data_hora_execucao_nulos,
    COUNT(*) FILTER (WHERE altura_onda IS NULL) AS altura_onda_nulos,
    COUNT(*) FILTER (WHERE direcao_onda IS NULL) AS direcao_onda_nulos,
    COUNT(*) FILTER (WHERE periodo_onda IS NULL) AS periodo_onda_nulos,
    COUNT(*) FILTER (WHERE altura_ondulacao IS NULL) AS altura_ondulacao_nulos,
    COUNT(*) FILTER (WHERE direcao_ondulacao IS NULL) AS direcao_ondulacao_nulos,
    COUNT(*) FILTER (WHERE periodo_ondulacao IS NULL) AS periodo_ondulacao_nulos,
    COUNT(*) FILTER (WHERE velocidade_vento IS NULL) AS velocidade_vento_nulos,
    COUNT(*) FILTER (WHERE direcao_vento IS NULL) AS direcao_vento_nulos,
    COUNT(*) FILTER (WHERE rajada_vento IS NULL) AS rajada_vento_nulos,
    COUNT(*) FILTER (WHERE nivel_do_mar IS NULL) AS nivel_do_mar_nulos,
    COUNT(*) FILTER (WHERE temperatura_agua IS NULL) AS temperatura_agua_nulos,
    COUNT(*) FILTER (WHERE precipitacao IS NULL) AS precipitacao_nulos,
    COUNT(*) FILTER (WHERE altura_onda_surf IS NULL) AS altura_onda_surf_nulos,
    COUNT(*) FILTER (WHERE tipo_vento IS NULL) AS tipo_vento_nulos,
    COUNT(*) FILTER (WHERE intensidade_vento IS NULL) AS intensidade_vento_nulos,
    COUNT(*) FILTER (WHERE indicador_surf IS NULL) AS indicador_surf_nulos,
    COUNT(*) FILTER (WHERE fontes IS NULL) AS fontes_nulos
FROM read_parquet({arquivos});


-- =====================================================
-- 3. DISTRIBUICAO DAS FONTES
-- =====================================================

SELECT
    id_pico,
    fontes,
    COUNT(*) AS registros
FROM read_parquet({arquivos})
GROUP BY id_pico, fontes
ORDER BY id_pico, registros DESC;


-- =====================================================
-- 4. ESTRUTURA E TIPOS DAS COLUNAS
-- =====================================================

DESCRIBE
SELECT *
FROM read_parquet({arquivos});