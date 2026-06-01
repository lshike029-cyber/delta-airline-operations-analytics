USE DeltaAirlineOps;
GO

SET NOCOUNT ON;

SELECT N'raw.flight_operations' AS table_name, COUNT_BIG(*) AS row_count
FROM raw.flight_operations
UNION ALL
SELECT N'raw.route_capacity', COUNT_BIG(*)
FROM raw.route_capacity
UNION ALL
SELECT N'raw.service_quality', COUNT_BIG(*)
FROM raw.service_quality
UNION ALL
SELECT N'raw.airport_weather_daily', COUNT_BIG(*)
FROM raw.airport_weather_daily
UNION ALL
SELECT N'raw.faa_aviation_facilities', COUNT_BIG(*)
FROM raw.faa_aviation_facilities
UNION ALL
SELECT N'raw.sec_companyfacts', COUNT_BIG(*)
FROM raw.sec_companyfacts;
GO

SELECT
    dataset_name,
    load_status,
    COUNT_BIG(*) AS file_count,
    SUM(loaded_rows) AS loaded_rows
FROM etl.load_audit
GROUP BY dataset_name, load_status
ORDER BY dataset_name, load_status;
GO

SELECT
    df.name AS logical_file_name,
    df.type_desc,
    CAST(df.size * 8.0 / 1024 AS decimal(12, 2)) AS allocated_mb,
    CAST(FILEPROPERTY(df.name, 'SpaceUsed') * 8.0 / 1024 AS decimal(12, 2)) AS used_mb,
    df.physical_name
FROM sys.database_files AS df;
GO
