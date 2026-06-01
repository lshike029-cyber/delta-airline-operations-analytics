USE master;
GO

IF DB_ID(N'DeltaAirlineOps') IS NULL
BEGIN
    CREATE DATABASE DeltaAirlineOps
    ON PRIMARY
    (
        NAME = N'DeltaAirlineOps',
        FILENAME = N'D:\sql_data\DeltaAirlineOps\DeltaAirlineOps.mdf',
        SIZE = 512MB,
        FILEGROWTH = 256MB,
        MAXSIZE = 9600MB
    )
    LOG ON
    (
        NAME = N'DeltaAirlineOps_log',
        FILENAME = N'D:\sql_data\DeltaAirlineOps\DeltaAirlineOps_log.ldf',
        SIZE = 256MB,
        FILEGROWTH = 128MB,
        MAXSIZE = 2048MB
    );
END;
GO

ALTER DATABASE DeltaAirlineOps SET RECOVERY SIMPLE;
GO

USE DeltaAirlineOps;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'raw')
    EXEC(N'CREATE SCHEMA raw AUTHORIZATION dbo;');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'stg')
    EXEC(N'CREATE SCHEMA stg AUTHORIZATION dbo;');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'etl')
    EXEC(N'CREATE SCHEMA etl AUTHORIZATION dbo;');
GO

IF OBJECT_ID(N'etl.load_audit', N'U') IS NULL
BEGIN
    CREATE TABLE etl.load_audit
    (
        audit_id            bigint IDENTITY(1, 1) NOT NULL PRIMARY KEY,
        dataset_name        varchar(80) NOT NULL,
        source_file         nvarchar(260) NOT NULL,
        source_rows         bigint NULL,
        loaded_rows         bigint NULL,
        load_status         varchar(20) NOT NULL,
        started_at          datetime2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
        completed_at        datetime2(0) NULL,
        notes               nvarchar(1000) NULL
    );
END;
GO

IF OBJECT_ID(N'stg.flight_operations', N'U') IS NULL
BEGIN
    CREATE TABLE stg.flight_operations
    (
        flight_date              nvarchar(30) NULL,
        [year]                   nvarchar(10) NULL,
        [quarter]                nvarchar(10) NULL,
        [month]                  nvarchar(10) NULL,
        day_of_month             nvarchar(10) NULL,
        day_of_week              nvarchar(10) NULL,
        reporting_airline        nvarchar(10) NULL,
        dot_airline_id           nvarchar(20) NULL,
        tail_number              nvarchar(30) NULL,
        flight_number            nvarchar(20) NULL,
        origin_airport_id        nvarchar(20) NULL,
        origin                   nvarchar(10) NULL,
        origin_city_name         nvarchar(120) NULL,
        origin_state             nvarchar(10) NULL,
        dest_airport_id          nvarchar(20) NULL,
        dest                     nvarchar(10) NULL,
        dest_city_name           nvarchar(120) NULL,
        dest_state               nvarchar(10) NULL,
        crs_dep_time             nvarchar(20) NULL,
        dep_time                 nvarchar(20) NULL,
        dep_delay                nvarchar(30) NULL,
        dep_delay_minutes        nvarchar(30) NULL,
        dep_del15                nvarchar(20) NULL,
        dep_time_blk             nvarchar(30) NULL,
        taxi_out                 nvarchar(30) NULL,
        wheels_off               nvarchar(20) NULL,
        wheels_on                nvarchar(20) NULL,
        taxi_in                  nvarchar(30) NULL,
        crs_arr_time             nvarchar(20) NULL,
        arr_time                 nvarchar(20) NULL,
        arr_delay                nvarchar(30) NULL,
        arr_delay_minutes        nvarchar(30) NULL,
        arr_del15                nvarchar(20) NULL,
        arr_time_blk             nvarchar(30) NULL,
        cancelled                nvarchar(20) NULL,
        cancellation_code        nvarchar(10) NULL,
        diverted                 nvarchar(20) NULL,
        crs_elapsed_time         nvarchar(30) NULL,
        actual_elapsed_time      nvarchar(30) NULL,
        air_time                 nvarchar(30) NULL,
        flights                  nvarchar(20) NULL,
        distance                 nvarchar(30) NULL,
        distance_group           nvarchar(20) NULL,
        carrier_delay            nvarchar(30) NULL,
        weather_delay            nvarchar(30) NULL,
        nas_delay                nvarchar(30) NULL,
        security_delay           nvarchar(30) NULL,
        late_aircraft_delay      nvarchar(30) NULL,
        source_file              nvarchar(120) NOT NULL,
        source_row_number        bigint NULL
    );
END;
GO

IF COL_LENGTH(N'stg.flight_operations', N'source_row_number') IS NULL
    ALTER TABLE stg.flight_operations ADD source_row_number bigint NULL;
GO

IF OBJECT_ID(N'raw.flight_operations', N'U') IS NULL
BEGIN
    CREATE TABLE raw.flight_operations
    (
        flight_date              date NULL,
        [year]                   smallint NULL,
        [quarter]                tinyint NULL,
        [month]                  tinyint NULL,
        day_of_month             tinyint NULL,
        day_of_week              tinyint NULL,
        reporting_airline        varchar(5) NULL,
        dot_airline_id           int NULL,
        tail_number              varchar(20) NULL,
        flight_number            varchar(10) NULL,
        origin_airport_id        int NULL,
        origin                   char(3) NULL,
        origin_city_name         nvarchar(100) NULL,
        origin_state             char(2) NULL,
        dest_airport_id          int NULL,
        dest                     char(3) NULL,
        dest_city_name           nvarchar(100) NULL,
        dest_state               char(2) NULL,
        crs_dep_time             smallint NULL,
        dep_time                 smallint NULL,
        dep_delay                decimal(9, 2) NULL,
        dep_delay_minutes        decimal(9, 2) NULL,
        dep_del15                tinyint NULL,
        dep_time_blk             varchar(15) NULL,
        taxi_out                 decimal(9, 2) NULL,
        wheels_off               smallint NULL,
        wheels_on                smallint NULL,
        taxi_in                  decimal(9, 2) NULL,
        crs_arr_time             smallint NULL,
        arr_time                 smallint NULL,
        arr_delay                decimal(9, 2) NULL,
        arr_delay_minutes        decimal(9, 2) NULL,
        arr_del15                tinyint NULL,
        arr_time_blk             varchar(15) NULL,
        cancelled                bit NULL,
        cancellation_code        char(1) NULL,
        diverted                 bit NULL,
        crs_elapsed_time         decimal(9, 2) NULL,
        actual_elapsed_time      decimal(9, 2) NULL,
        air_time                 decimal(9, 2) NULL,
        flights                  decimal(5, 2) NULL,
        distance                 decimal(9, 2) NULL,
        distance_group           tinyint NULL,
        carrier_delay            decimal(9, 2) NULL,
        weather_delay            decimal(9, 2) NULL,
        nas_delay                decimal(9, 2) NULL,
        security_delay           decimal(9, 2) NULL,
        late_aircraft_delay      decimal(9, 2) NULL,
        source_file              nvarchar(120) NOT NULL
    );
END;
GO

IF OBJECT_ID(N'stg.route_capacity', N'U') IS NULL
BEGIN
    CREATE TABLE stg.route_capacity
    (
        departures_scheduled     nvarchar(30) NULL,
        departures_performed     nvarchar(30) NULL,
        seats                    nvarchar(30) NULL,
        passengers               nvarchar(30) NULL,
        distance                 nvarchar(30) NULL,
        unique_carrier           nvarchar(10) NULL,
        unique_carrier_name      nvarchar(120) NULL,
        origin_airport_id        nvarchar(20) NULL,
        origin                   nvarchar(10) NULL,
        origin_city_name         nvarchar(120) NULL,
        origin_state             nvarchar(10) NULL,
        dest_airport_id          nvarchar(20) NULL,
        dest                     nvarchar(10) NULL,
        dest_city_name           nvarchar(120) NULL,
        dest_state               nvarchar(10) NULL,
        aircraft_type            nvarchar(20) NULL,
        [year]                   nvarchar(10) NULL,
        [quarter]                nvarchar(10) NULL,
        [month]                  nvarchar(10) NULL,
        service_class            nvarchar(10) NULL,
        source_file              nvarchar(120) NOT NULL
    );
END;
GO

IF OBJECT_ID(N'raw.route_capacity', N'U') IS NULL
BEGIN
    CREATE TABLE raw.route_capacity
    (
        departures_scheduled     decimal(12, 2) NULL,
        departures_performed     decimal(12, 2) NULL,
        seats                    decimal(16, 2) NULL,
        passengers               decimal(16, 2) NULL,
        distance                 decimal(10, 2) NULL,
        unique_carrier           varchar(5) NULL,
        unique_carrier_name      nvarchar(120) NULL,
        origin_airport_id        int NULL,
        origin                   char(3) NULL,
        origin_city_name         nvarchar(100) NULL,
        origin_state             char(2) NULL,
        dest_airport_id          int NULL,
        dest                     char(3) NULL,
        dest_city_name           nvarchar(100) NULL,
        dest_state               char(2) NULL,
        aircraft_type            varchar(10) NULL,
        [year]                   smallint NULL,
        [quarter]                tinyint NULL,
        [month]                  tinyint NULL,
        service_class            char(1) NULL,
        source_file              nvarchar(120) NOT NULL
    );
END;
GO

IF OBJECT_ID(N'raw.service_quality', N'U') IS NULL
BEGIN
    CREATE TABLE raw.service_quality
    (
        [year]                   smallint NULL,
        [month]                  tinyint NULL,
        [quarter]                tinyint NULL,
        airline_id               int NULL,
        carrier                  varchar(5) NULL,
        carrier_name             nvarchar(120) NULL,
        unique_carrier           varchar(5) NULL,
        unique_carrier_name      nvarchar(120) NULL,
        passengers               bigint NULL,
        mishandled_baggage       bigint NULL,
        enplaned_baggage         bigint NULL,
        mishandled_wchr_sctr     bigint NULL,
        enplaned_wchr_sctr       bigint NULL,
        form_type                varchar(30) NULL,
        source_file              nvarchar(120) NOT NULL
    );
END;
GO

IF OBJECT_ID(N'raw.airport_weather_daily', N'U') IS NULL
BEGIN
    CREATE TABLE raw.airport_weather_daily
    (
        airport_iata             char(3) NOT NULL,
        station_id               varchar(20) NOT NULL,
        station_name             nvarchar(180) NULL,
        weather_date             date NOT NULL,
        precipitation_inches     decimal(9, 2) NULL,
        snow_inches              decimal(9, 2) NULL,
        snow_depth_inches        decimal(9, 2) NULL,
        avg_temperature_f        decimal(7, 2) NULL,
        max_temperature_f        decimal(7, 2) NULL,
        min_temperature_f        decimal(7, 2) NULL,
        avg_wind_speed_mph       decimal(7, 2) NULL,
        fastest_2min_wind_mph    decimal(7, 2) NULL,
        fastest_5sec_wind_mph    decimal(7, 2) NULL,
        fog_flag                 bit NOT NULL,
        thunder_flag             bit NOT NULL,
        source_file              nvarchar(120) NOT NULL
    );
END;
GO

IF OBJECT_ID(N'raw.faa_aviation_facilities', N'U') IS NULL
BEGIN
    CREATE TABLE raw.faa_aviation_facilities
    (
        airport_id               varchar(10) NULL,
        icao_id                  varchar(10) NULL,
        airport_name             nvarchar(180) NULL,
        city                     nvarchar(100) NULL,
        state_code               varchar(5) NULL,
        state_name               nvarchar(80) NULL,
        country_code             varchar(5) NULL,
        facility_use_code        varchar(10) NULL,
        airport_status           varchar(10) NULL,
        site_type_code           varchar(10) NULL,
        latitude                 decimal(12, 8) NULL,
        longitude                decimal(12, 8) NULL,
        elevation_feet           decimal(12, 2) NULL,
        source_file              nvarchar(120) NOT NULL
    );
END;
GO

IF OBJECT_ID(N'raw.sec_companyfacts', N'U') IS NULL
BEGIN
    CREATE TABLE raw.sec_companyfacts
    (
        ticker                   varchar(10) NOT NULL,
        cik                      char(10) NOT NULL,
        company_name             nvarchar(180) NOT NULL,
        downloaded_at            datetime2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
        source_file              nvarchar(120) NOT NULL,
        companyfacts_json        nvarchar(max) NOT NULL,
        CONSTRAINT pk_raw_sec_companyfacts PRIMARY KEY (ticker)
    );
END;
GO
