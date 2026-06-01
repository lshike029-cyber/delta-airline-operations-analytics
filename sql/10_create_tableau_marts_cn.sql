USE DeltaAirlineOps;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'mart')
    EXEC(N'CREATE SCHEMA mart AUTHORIZATION dbo;');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'viz')
    EXEC(N'CREATE SCHEMA viz AUTHORIZATION dbo;');
GO

/* =========================================================
   1. 中文维度表
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_carrier_dimension;
GO

CREATE TABLE mart.cn_carrier_dimension
(
    航司代码           varchar(5) NOT NULL PRIMARY KEY,
    航司中文名称       nvarchar(80) NOT NULL,
    航司英文名称       nvarchar(120) NOT NULL,
    是否重点分析航司   nvarchar(2) NOT NULL,
    是否达美航空       nvarchar(2) NOT NULL
);
GO

INSERT INTO mart.cn_carrier_dimension
(
    航司代码, 航司中文名称, 航司英文名称, 是否重点分析航司, 是否达美航空
)
VALUES
    ('DL', N'达美航空',       N'Delta Air Lines',       N'是', N'是'),
    ('AA', N'美国航空',       N'American Airlines',     N'是', N'否'),
    ('UA', N'美国联合航空',   N'United Airlines',       N'是', N'否'),
    ('WN', N'西南航空',       N'Southwest Airlines',    N'是', N'否'),
    ('B6', N'捷蓝航空',       N'JetBlue Airways',       N'否', N'否'),
    ('AS', N'阿拉斯加航空',   N'Alaska Airlines',       N'否', N'否'),
    ('NK', N'精神航空',       N'Spirit Airlines',       N'否', N'否'),
    ('F9', N'边疆航空',       N'Frontier Airlines',     N'否', N'否'),
    ('G4', N'忠实航空',       N'Allegiant Air',         N'否', N'否'),
    ('HA', N'夏威夷航空',     N'Hawaiian Airlines',     N'否', N'否'),
    ('9E', N'奋进航空',       N'Endeavor Air',          N'否', N'否'),
    ('YX', N'共和航空',       N'Republic Airways',      N'否', N'否'),
    ('OH', N'PSA 航空',       N'PSA Airlines',          N'否', N'否'),
    ('OO', N'天西航空',       N'SkyWest Airlines',      N'否', N'否'),
    ('MQ', N'Envoy 航空',     N'Envoy Air',             N'否', N'否'),
    ('QX', N'地平线航空',     N'Horizon Air',           N'否', N'否'),
    ('YV', N'梅萨航空',       N'Mesa Airlines',         N'否', N'否'),
    ('ZW', N'威斯康星航空',   N'Air Wisconsin',         N'否', N'否'),
    ('C5', N'科穆特航空',     N'CommuteAir',            N'否', N'否'),
    ('PT', N'皮埃蒙特航空',   N'Piedmont Airlines',     N'否', N'否'),
    ('EV', N'快运喷气航空',   N'ExpressJet Airlines',   N'否', N'否');
GO

DROP TABLE IF EXISTS mart.cn_airport_dimension;
GO

;WITH airport_source AS
(
    SELECT
        origin AS 机场代码,
        MIN(origin_city_name) AS 城市英文名称,
        MIN(origin_state) AS 州代码
    FROM raw.flight_operations
    WHERE origin IS NOT NULL
    GROUP BY origin
    UNION ALL
    SELECT
        dest,
        MIN(dest_city_name),
        MIN(dest_state)
    FROM raw.flight_operations
    WHERE dest IS NOT NULL
    GROUP BY dest
),
airports AS
(
    SELECT
        机场代码,
        MIN(城市英文名称) AS 城市英文名称,
        MIN(州代码) AS 州代码
    FROM airport_source
    GROUP BY 机场代码
)
SELECT
    d.机场代码,
    d.城市英文名称,
    d.州代码,
    CAST(f.latitude AS decimal(12, 8)) AS 纬度,
    CAST(f.longitude AS decimal(12, 8)) AS 经度,
    CAST(f.airport_name AS nvarchar(180)) AS 机场英文名称
INTO mart.cn_airport_dimension
FROM airports AS d
OUTER APPLY
(
    SELECT TOP (1)
        latitude,
        longitude,
        airport_name
    FROM raw.faa_aviation_facilities AS f
    WHERE f.airport_id = d.机场代码
    ORDER BY CASE WHEN f.site_type_code = 'A' THEN 0 ELSE 1 END, f.airport_name
) AS f
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 0.1);
GO

CREATE UNIQUE CLUSTERED INDEX cix_cn_airport_dimension
    ON mart.cn_airport_dimension(机场代码);
GO

/* =========================================================
   2. 航司月度管理层总览
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_executive_monthly;
GO

SELECT
    DATEFROMPARTS(f.[year], f.[month], 1) AS 月份,
    f.reporting_airline AS 航司代码,
    COALESCE(c.航司中文名称, f.reporting_airline) AS 航司名称,
    COALESCE(c.是否重点分析航司, N'否') AS 是否重点分析航司,
    COUNT_BIG(*) AS 航班总数,
    SUM(CASE WHEN f.cancelled = 0 THEN 1 ELSE 0 END) AS 实际执飞航班数,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS 取消航班数,
    SUM(CASE WHEN f.diverted = 1 THEN 1 ELSE 0 END) AS 备降航班数,
    SUM(CASE WHEN f.arr_del15 = 1 THEN 1 ELSE 0 END) AS 到达延误十五分钟以上航班数,
    CAST(100.0 * SUM(CASE WHEN f.cancelled = 0 AND ISNULL(f.arr_del15, 0) = 0 THEN 1 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN f.cancelled = 0 THEN 1 ELSE 0 END), 0) AS decimal(10, 2)) AS 准点率百分比,
    CAST(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END)
         / NULLIF(COUNT_BIG(*), 0) AS decimal(10, 2)) AS 取消率百分比,
    CAST(AVG(CASE WHEN f.cancelled = 0 THEN CAST(f.arr_delay_minutes AS decimal(12, 2)) END)
         AS decimal(10, 2)) AS 平均到达延误分钟数,
    CAST(AVG(CASE WHEN f.cancelled = 0 THEN CAST(f.dep_delay_minutes AS decimal(12, 2)) END)
         AS decimal(10, 2)) AS 平均出发延误分钟数,
    CAST(SUM(ISNULL(f.carrier_delay, 0)) AS decimal(18, 2)) AS 航司原因延误分钟数,
    CAST(SUM(ISNULL(f.weather_delay, 0)) AS decimal(18, 2)) AS 天气原因延误分钟数,
    CAST(SUM(ISNULL(f.nas_delay, 0)) AS decimal(18, 2)) AS 空管系统延误分钟数,
    CAST(SUM(ISNULL(f.security_delay, 0)) AS decimal(18, 2)) AS 安保原因延误分钟数,
    CAST(SUM(ISNULL(f.late_aircraft_delay, 0)) AS decimal(18, 2)) AS 前序航班延误分钟数
INTO mart.cn_executive_monthly
FROM raw.flight_operations AS f
LEFT JOIN mart.cn_carrier_dimension AS c
    ON c.航司代码 = f.reporting_airline
GROUP BY DATEFROMPARTS(f.[year], f.[month], 1), f.reporting_airline,
         COALESCE(c.航司中文名称, f.reporting_airline),
         COALESCE(c.是否重点分析航司, N'否')
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 0.1);
GO

CREATE UNIQUE CLUSTERED INDEX cix_cn_executive_monthly
    ON mart.cn_executive_monthly(月份, 航司代码);
GO

/* =========================================================
   3. 机场月度可靠性地图
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_airport_reliability_monthly;
GO

;WITH weather_monthly AS
(
    SELECT
        airport_iata AS 机场代码,
        DATEFROMPARTS(YEAR(weather_date), MONTH(weather_date), 1) AS 月份,
        SUM(CASE WHEN precipitation_inches > 0 THEN 1 ELSE 0 END) AS 降水天数,
        SUM(CASE WHEN snow_inches > 0 OR snow_depth_inches > 0 THEN 1 ELSE 0 END) AS 降雪天数,
        SUM(CASE WHEN avg_wind_speed_mph >= 15 OR fastest_2min_wind_mph >= 30 OR fastest_5sec_wind_mph >= 40 THEN 1 ELSE 0 END) AS 大风天数,
        SUM(CASE WHEN fog_flag = 1 THEN 1 ELSE 0 END) AS 雾天数,
        SUM(CASE WHEN thunder_flag = 1 THEN 1 ELSE 0 END) AS 雷暴天数
    FROM raw.airport_weather_daily
    GROUP BY airport_iata, DATEFROMPARTS(YEAR(weather_date), MONTH(weather_date), 1)
)
SELECT
    DATEFROMPARTS(f.[year], f.[month], 1) AS 月份,
    f.reporting_airline AS 航司代码,
    COALESCE(c.航司中文名称, f.reporting_airline) AS 航司名称,
    f.origin AS 出发机场代码,
    a.机场英文名称 AS 出发机场名称,
    a.城市英文名称 AS 出发城市,
    a.州代码 AS 出发州,
    a.纬度,
    a.经度,
    COUNT_BIG(*) AS 航班总数,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS 取消航班数,
    SUM(CASE WHEN f.arr_del15 = 1 THEN 1 ELSE 0 END) AS 到达延误十五分钟以上航班数,
    CAST(100.0 * SUM(CASE WHEN f.cancelled = 0 AND ISNULL(f.arr_del15, 0) = 0 THEN 1 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN f.cancelled = 0 THEN 1 ELSE 0 END), 0) AS decimal(10, 2)) AS 准点率百分比,
    CAST(100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END)
         / NULLIF(COUNT_BIG(*), 0) AS decimal(10, 2)) AS 取消率百分比,
    CAST(AVG(CASE WHEN f.cancelled = 0 THEN CAST(f.arr_delay_minutes AS decimal(12, 2)) END)
         AS decimal(10, 2)) AS 平均到达延误分钟数,
    ISNULL(w.降水天数, 0) AS 降水天数,
    ISNULL(w.降雪天数, 0) AS 降雪天数,
    ISNULL(w.大风天数, 0) AS 大风天数,
    ISNULL(w.雾天数, 0) AS 雾天数,
    ISNULL(w.雷暴天数, 0) AS 雷暴天数,
    CAST(
        0.45 * (100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT_BIG(*), 0))
      + 0.35 * (100.0 * SUM(CASE WHEN f.arr_del15 = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT_BIG(*), 0))
      + 0.20 * AVG(CASE WHEN f.cancelled = 0 THEN ISNULL(f.arr_delay_minutes, 0) ELSE 0 END)
        AS decimal(10, 2)
    ) AS 运营风险评分
INTO mart.cn_airport_reliability_monthly
FROM raw.flight_operations AS f
LEFT JOIN mart.cn_carrier_dimension AS c
    ON c.航司代码 = f.reporting_airline
LEFT JOIN mart.cn_airport_dimension AS a
    ON a.机场代码 = f.origin
LEFT JOIN weather_monthly AS w
    ON w.机场代码 = f.origin
   AND w.月份 = DATEFROMPARTS(f.[year], f.[month], 1)
GROUP BY DATEFROMPARTS(f.[year], f.[month], 1), f.reporting_airline,
         COALESCE(c.航司中文名称, f.reporting_airline),
         f.origin, a.机场英文名称, a.城市英文名称, a.州代码, a.纬度, a.经度,
         ISNULL(w.降水天数, 0), ISNULL(w.降雪天数, 0), ISNULL(w.大风天数, 0),
         ISNULL(w.雾天数, 0), ISNULL(w.雷暴天数, 0)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 0.1);
GO

CREATE CLUSTERED INDEX cix_cn_airport_reliability_monthly
    ON mart.cn_airport_reliability_monthly(月份, 航司代码, 出发机场代码);
GO

/* =========================================================
   4. 航线月度优先级清单
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_route_priority_monthly;
GO

;WITH operations AS
(
    SELECT
        DATEFROMPARTS([year], [month], 1) AS 月份,
        reporting_airline AS 航司代码,
        origin AS 出发机场代码,
        dest AS 到达机场代码,
        COUNT_BIG(*) AS 航班总数,
        SUM(CASE WHEN cancelled = 1 THEN 1 ELSE 0 END) AS 取消航班数,
        SUM(CASE WHEN arr_del15 = 1 THEN 1 ELSE 0 END) AS 到达延误十五分钟以上航班数,
        CAST(AVG(CASE WHEN cancelled = 0 THEN CAST(arr_delay_minutes AS decimal(12, 2)) END)
             AS decimal(10, 2)) AS 平均到达延误分钟数,
        CAST(SUM(ISNULL(carrier_delay, 0)) AS decimal(18, 2)) AS 航司原因延误分钟数,
        CAST(SUM(ISNULL(weather_delay, 0)) AS decimal(18, 2)) AS 天气原因延误分钟数,
        CAST(SUM(ISNULL(nas_delay, 0)) AS decimal(18, 2)) AS 空管系统延误分钟数,
        CAST(SUM(ISNULL(late_aircraft_delay, 0)) AS decimal(18, 2)) AS 前序航班延误分钟数
    FROM raw.flight_operations
    GROUP BY DATEFROMPARTS([year], [month], 1), reporting_airline, origin, dest
),
capacity AS
(
    SELECT
        DATEFROMPARTS([year], [month], 1) AS 月份,
        unique_carrier AS 航司代码,
        origin AS 出发机场代码,
        dest AS 到达机场代码,
        SUM(passengers) AS 旅客数,
        SUM(seats) AS 座位数,
        SUM(departures_performed) AS 实际执飞班次
    FROM raw.route_capacity
    WHERE service_class = 'F'
    GROUP BY DATEFROMPARTS([year], [month], 1), unique_carrier, origin, dest
)
SELECT
    o.月份,
    o.航司代码,
    COALESCE(c.航司中文名称, o.航司代码) AS 航司名称,
    o.出发机场代码,
    oa.机场英文名称 AS 出发机场名称,
    oa.城市英文名称 AS 出发城市,
    oa.纬度 AS 出发纬度,
    oa.经度 AS 出发经度,
    o.到达机场代码,
    da.机场英文名称 AS 到达机场名称,
    da.城市英文名称 AS 到达城市,
    da.纬度 AS 到达纬度,
    da.经度 AS 到达经度,
    CONCAT(o.出发机场代码, ' → ', o.到达机场代码) AS 航线,
    o.航班总数,
    o.取消航班数,
    o.到达延误十五分钟以上航班数,
    CAST(100.0 * o.取消航班数 / NULLIF(o.航班总数, 0) AS decimal(10, 2)) AS 取消率百分比,
    CAST(100.0 * o.到达延误十五分钟以上航班数 / NULLIF(o.航班总数, 0) AS decimal(10, 2)) AS 延误率百分比,
    o.平均到达延误分钟数,
    CAST(ISNULL(cp.旅客数, 0) AS decimal(18, 2)) AS 旅客数,
    CAST(ISNULL(cp.座位数, 0) AS decimal(18, 2)) AS 座位数,
    CAST(100.0 * cp.旅客数 / NULLIF(cp.座位数, 0) AS decimal(10, 2)) AS 客座率百分比,
    o.航司原因延误分钟数,
    o.天气原因延误分钟数,
    o.空管系统延误分钟数,
    o.前序航班延误分钟数,
    CAST(
        0.40 * (100.0 * o.到达延误十五分钟以上航班数 / NULLIF(o.航班总数, 0))
      + 0.30 * (100.0 * o.取消航班数 / NULLIF(o.航班总数, 0))
      + 0.20 * ISNULL(o.平均到达延误分钟数, 0)
      + 0.10 * LOG10(1.0 + o.航班总数)
        AS decimal(10, 2)
    ) AS 航线风险评分
INTO mart.cn_route_priority_monthly
FROM operations AS o
LEFT JOIN capacity AS cp
    ON cp.月份 = o.月份
   AND cp.航司代码 = o.航司代码
   AND cp.出发机场代码 = o.出发机场代码
   AND cp.到达机场代码 = o.到达机场代码
LEFT JOIN mart.cn_carrier_dimension AS c
    ON c.航司代码 = o.航司代码
LEFT JOIN mart.cn_airport_dimension AS oa
    ON oa.机场代码 = o.出发机场代码
LEFT JOIN mart.cn_airport_dimension AS da
    ON da.机场代码 = o.到达机场代码
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 0.1);
GO

CREATE CLUSTERED INDEX cix_cn_route_priority_monthly
    ON mart.cn_route_priority_monthly(月份, 航司代码, 出发机场代码, 到达机场代码);
GO

/* =========================================================
   5. 延误原因分析
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_delay_cause_monthly;
GO

SELECT
    DATEFROMPARTS([year], [month], 1) AS 月份,
    reporting_airline AS 航司代码,
    COALESCE(c.航司中文名称, reporting_airline) AS 航司名称,
    CAST(SUM(ISNULL(carrier_delay, 0)) AS decimal(18, 2)) AS 航司原因延误分钟数,
    CAST(SUM(ISNULL(weather_delay, 0)) AS decimal(18, 2)) AS 天气原因延误分钟数,
    CAST(SUM(ISNULL(nas_delay, 0)) AS decimal(18, 2)) AS 空管系统延误分钟数,
    CAST(SUM(ISNULL(security_delay, 0)) AS decimal(18, 2)) AS 安保原因延误分钟数,
    CAST(SUM(ISNULL(late_aircraft_delay, 0)) AS decimal(18, 2)) AS 前序航班延误分钟数
INTO mart.cn_delay_cause_monthly
FROM raw.flight_operations AS f
LEFT JOIN mart.cn_carrier_dimension AS c
    ON c.航司代码 = f.reporting_airline
GROUP BY DATEFROMPARTS([year], [month], 1), reporting_airline,
         COALESCE(c.航司中文名称, reporting_airline)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 0.1);
GO

CREATE UNIQUE CLUSTERED INDEX cix_cn_delay_cause_monthly
    ON mart.cn_delay_cause_monthly(月份, 航司代码);
GO

DROP TABLE IF EXISTS mart.cn_delay_cause_long;
GO

SELECT 月份, 航司代码, 航司名称, N'航司自身原因' AS 延误原因, 航司原因延误分钟数 AS 延误分钟数
INTO mart.cn_delay_cause_long
FROM mart.cn_delay_cause_monthly
UNION ALL
SELECT 月份, 航司代码, 航司名称, N'天气原因', 天气原因延误分钟数
FROM mart.cn_delay_cause_monthly
UNION ALL
SELECT 月份, 航司代码, 航司名称, N'空管系统原因', 空管系统延误分钟数
FROM mart.cn_delay_cause_monthly
UNION ALL
SELECT 月份, 航司代码, 航司名称, N'安保原因', 安保原因延误分钟数
FROM mart.cn_delay_cause_monthly
UNION ALL
SELECT 月份, 航司代码, 航司名称, N'前序航班延误', 前序航班延误分钟数
FROM mart.cn_delay_cause_monthly;
GO

CREATE CLUSTERED INDEX cix_cn_delay_cause_long
    ON mart.cn_delay_cause_long(月份, 航司代码, 延误原因);
GO

/* =========================================================
   6. 延误传播热力图
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_delay_propagation_heatmap;
GO

SELECT
    flight_date AS 日期,
    reporting_airline AS 航司代码,
    COALESCE(c.航司中文名称, reporting_airline) AS 航司名称,
    dep_time_blk AS 计划出发时间段,
    CASE DATEPART(WEEKDAY, flight_date)
        WHEN 1 THEN N'星期日'
        WHEN 2 THEN N'星期一'
        WHEN 3 THEN N'星期二'
        WHEN 4 THEN N'星期三'
        WHEN 5 THEN N'星期四'
        WHEN 6 THEN N'星期五'
        WHEN 7 THEN N'星期六'
    END AS 星期名称,
    DATEPART(WEEKDAY, flight_date) AS 星期序号,
    COUNT_BIG(*) AS 航班总数,
    SUM(CASE WHEN arr_del15 = 1 THEN 1 ELSE 0 END) AS 到达延误十五分钟以上航班数,
    CAST(100.0 * SUM(CASE WHEN arr_del15 = 1 THEN 1 ELSE 0 END)
         / NULLIF(COUNT_BIG(*), 0) AS decimal(10, 2)) AS 延误率百分比,
    CAST(AVG(CASE WHEN cancelled = 0 THEN CAST(arr_delay_minutes AS decimal(12, 2)) END)
         AS decimal(10, 2)) AS 平均到达延误分钟数
INTO mart.cn_delay_propagation_heatmap
FROM raw.flight_operations AS f
LEFT JOIN mart.cn_carrier_dimension AS c
    ON c.航司代码 = f.reporting_airline
WHERE dep_time_blk IS NOT NULL
GROUP BY flight_date, reporting_airline, COALESCE(c.航司中文名称, reporting_airline),
         dep_time_blk, DATEPART(WEEKDAY, flight_date)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 0.1);
GO

CREATE CLUSTERED INDEX cix_cn_delay_propagation_heatmap
    ON mart.cn_delay_propagation_heatmap(日期, 航司代码, 计划出发时间段);
GO

/* =========================================================
   7. 服务质量月度表
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_service_quality_monthly;
GO

SELECT
    DATEFROMPARTS(s.[year], s.[month], 1) AS 月份,
    s.carrier AS 航司代码,
    COALESCE(c.航司中文名称, s.carrier_name) AS 航司名称,
    s.carrier_name AS 航司英文名称,
    s.passengers AS 旅客人数,
    s.enplaned_baggage AS 托运行李件数,
    s.mishandled_baggage AS 异常行李件数,
    CAST(1000.0 * s.mishandled_baggage / NULLIF(s.enplaned_baggage, 0) AS decimal(10, 2))
        AS 每千件托运行李异常数,
    s.enplaned_wchr_sctr AS 托运轮椅及代步设备件数,
    s.mishandled_wchr_sctr AS 异常轮椅及代步设备件数,
    CAST(100.0 * s.mishandled_wchr_sctr / NULLIF(s.enplaned_wchr_sctr, 0) AS decimal(10, 2))
        AS 轮椅及代步设备异常率百分比,
    s.form_type AS 报表类型
INTO mart.cn_service_quality_monthly
FROM raw.service_quality AS s
LEFT JOIN mart.cn_carrier_dimension AS c
    ON c.航司代码 = s.carrier;
GO

CREATE CLUSTERED INDEX cix_cn_service_quality_monthly
    ON mart.cn_service_quality_monthly(月份, 航司代码);
GO

/* =========================================================
   8. Delta 重点行动清单
   ========================================================= */
DROP TABLE IF EXISTS mart.cn_delta_action_list;
GO

;WITH ranked AS
(
    SELECT
        *,
        ROW_NUMBER() OVER
        (
            PARTITION BY 月份
            ORDER BY 航线风险评分 DESC, 航班总数 DESC
        ) AS 月度风险排名
    FROM mart.cn_route_priority_monthly
    WHERE 航司代码 = 'DL'
      AND 航班总数 >= 30
)
SELECT
    月份,
    月度风险排名,
    航线,
    出发机场代码,
    到达机场代码,
    航班总数,
    旅客数,
    客座率百分比,
    延误率百分比,
    取消率百分比,
    平均到达延误分钟数,
    航线风险评分,
    CASE
        WHEN 天气原因延误分钟数 >= 航司原因延误分钟数
         AND 天气原因延误分钟数 >= 空管系统延误分钟数
         AND 天气原因延误分钟数 >= 前序航班延误分钟数 THEN N'天气冲击'
        WHEN 前序航班延误分钟数 >= 航司原因延误分钟数
         AND 前序航班延误分钟数 >= 空管系统延误分钟数 THEN N'前序航班传播'
        WHEN 空管系统延误分钟数 >= 航司原因延误分钟数 THEN N'空管系统压力'
        ELSE N'航司自身运营'
    END AS 首要改善方向
INTO mart.cn_delta_action_list
FROM ranked
WHERE 月度风险排名 <= 30;
GO

CREATE UNIQUE CLUSTERED INDEX cix_cn_delta_action_list
    ON mart.cn_delta_action_list(月份, 月度风险排名);
GO

/* =========================================================
   9. 中文 Tableau 视图
   ========================================================= */
DROP VIEW IF EXISTS viz.管理层总览;
GO
CREATE VIEW viz.管理层总览 AS
SELECT * FROM mart.cn_executive_monthly;
GO

DROP VIEW IF EXISTS viz.机场可靠性地图;
GO
CREATE VIEW viz.机场可靠性地图 AS
SELECT * FROM mart.cn_airport_reliability_monthly;
GO

DROP VIEW IF EXISTS viz.航线网络与风险;
GO
CREATE VIEW viz.航线网络与风险 AS
SELECT * FROM mart.cn_route_priority_monthly;
GO

DROP VIEW IF EXISTS viz.延误原因分析;
GO
CREATE VIEW viz.延误原因分析 AS
SELECT * FROM mart.cn_delay_cause_long;
GO

DROP VIEW IF EXISTS viz.延误传播热力图;
GO
CREATE VIEW viz.延误传播热力图 AS
SELECT * FROM mart.cn_delay_propagation_heatmap;
GO

DROP VIEW IF EXISTS viz.服务质量分析;
GO
CREATE VIEW viz.服务质量分析 AS
SELECT * FROM mart.cn_service_quality_monthly;
GO

DROP VIEW IF EXISTS viz.达美航空行动清单;
GO
CREATE VIEW viz.达美航空行动清单 AS
SELECT * FROM mart.cn_delta_action_list;
GO

DROP VIEW IF EXISTS viz.机场维度;
GO
CREATE VIEW viz.机场维度 AS
SELECT * FROM mart.cn_airport_dimension;
GO

SELECT
    N'viz.管理层总览' AS 可视化表,
    COUNT_BIG(*) AS 行数
FROM viz.管理层总览
UNION ALL SELECT N'viz.机场可靠性地图', COUNT_BIG(*) FROM viz.机场可靠性地图
UNION ALL SELECT N'viz.航线网络与风险', COUNT_BIG(*) FROM viz.航线网络与风险
UNION ALL SELECT N'viz.延误原因分析', COUNT_BIG(*) FROM viz.延误原因分析
UNION ALL SELECT N'viz.延误传播热力图', COUNT_BIG(*) FROM viz.延误传播热力图
UNION ALL SELECT N'viz.服务质量分析', COUNT_BIG(*) FROM viz.服务质量分析
UNION ALL SELECT N'viz.达美航空行动清单', COUNT_BIG(*) FROM viz.达美航空行动清单
UNION ALL SELECT N'viz.机场维度', COUNT_BIG(*) FROM viz.机场维度;
GO
