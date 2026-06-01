USE DeltaAirlineOps;
GO

SET NOCOUNT ON;

/* 1. 查看可以直接连接 Tableau 的中文视图。 */
SELECT
    s.name AS 模式名称,
    v.name AS 中文视图名称
FROM sys.views AS v
JOIN sys.schemas AS s
    ON s.schema_id = v.schema_id
WHERE s.name = N'viz'
ORDER BY v.name;
GO

/* 2. 管理层总览：达美航空与三家主要竞争航司。 */
SELECT
    月份,
    航司名称,
    航班总数,
    准点率百分比,
    取消率百分比,
    平均到达延误分钟数
FROM viz.管理层总览
WHERE 是否重点分析航司 = N'是'
ORDER BY 月份 DESC, 航司代码;
GO

/* 3. 机场地图：查看达美航空最新月份中风险最高的机场。 */
SELECT TOP (30)
    月份,
    航司名称,
    出发机场代码,
    出发机场名称,
    出发城市,
    纬度,
    经度,
    航班总数,
    准点率百分比,
    取消率百分比,
    运营风险评分
FROM viz.机场可靠性地图
WHERE 航司代码 = 'DL'
  AND 月份 = (SELECT MAX(月份) FROM viz.机场可靠性地图)
ORDER BY 运营风险评分 DESC, 航班总数 DESC;
GO

/* 4. 航线风险：达美航空最新月份的重点改善航线。 */
SELECT TOP (30)
    月份,
    月度风险排名,
    航线,
    航班总数,
    旅客数,
    客座率百分比,
    延误率百分比,
    取消率百分比,
    航线风险评分,
    首要改善方向
FROM viz.达美航空行动清单
WHERE 月份 = (SELECT MAX(月份) FROM viz.达美航空行动清单)
ORDER BY 月度风险排名;
GO

/* 5. 延误传播：按计划出发时段观察延误率。 */
SELECT
    计划出发时间段,
    CAST(AVG(延误率百分比) AS decimal(10, 2)) AS 平均延误率百分比
FROM viz.延误传播热力图
WHERE 航司代码 = 'DL'
GROUP BY 计划出发时间段
ORDER BY 计划出发时间段;
GO

/* 6. 数据质量提示：机场地图中缺少 FAA 坐标的记录。 */
SELECT
    COUNT_BIG(*) AS 地图总行数,
    SUM(CASE WHEN 纬度 IS NULL OR 经度 IS NULL THEN 1 ELSE 0 END) AS 缺少经纬度行数
FROM viz.机场可靠性地图;
GO
