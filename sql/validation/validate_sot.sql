-- =====================================================
-- 3. RASTREABILIDADE DAS FONTES
-- =====================================================

SELECT 'wave_height' AS parametro, wave_height_source AS fonte, COUNT(*) AS registros
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'wave_direction', wave_direction_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'wave_period', wave_period_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'swell_height', swell_height_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'swell_direction', swell_direction_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'swell_period', swell_period_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'wind_speed', wind_speed_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'wind_direction', wind_direction_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'gust', gust_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'sea_level', sea_level_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'water_temperature', water_temperature_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

UNION ALL

SELECT 'precipitation', precipitation_source, COUNT(*)
FROM read_parquet('data/sot/stormglass/2026/10/30/stormglass_20261030T170857Z.parquet')
GROUP BY 1, 2

ORDER BY parametro, fonte;  