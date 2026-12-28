-- =====================================================
-- 3. RASTREABILIDADE DAS FONTES
-- =====================================================

SELECT id_pico, 'wave_height' AS parametro, wave_height_source AS fonte, COUNT(*) AS registros
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'wave_direction', wave_direction_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'wave_period', wave_period_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'swell_height', swell_height_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'swell_direction', swell_direction_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'swell_period', swell_period_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'wind_speed', wind_speed_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'wind_direction', wind_direction_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'gust', gust_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'sea_level', sea_level_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'water_temperature', water_temperature_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

UNION ALL

SELECT id_pico, 'precipitation', precipitation_source, COUNT(*)
FROM read_parquet({arquivos})
GROUP BY 1, 2, 3

ORDER BY id_pico, parametro, fonte;  