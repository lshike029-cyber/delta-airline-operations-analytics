USE DeltaAirlineOps;
GO

SET NOCOUNT ON;

SELECT N'viz.管理层总览' AS 可视化表, COUNT_BIG(*) AS 行数 FROM viz.管理层总览
UNION ALL SELECT N'viz.机场可靠性地图', COUNT_BIG(*) FROM viz.机场可靠性地图
UNION ALL SELECT N'viz.航线网络与风险', COUNT_BIG(*) FROM viz.航线网络与风险
UNION ALL SELECT N'viz.延误原因分析', COUNT_BIG(*) FROM viz.延误原因分析
UNION ALL SELECT N'viz.延误传播热力图', COUNT_BIG(*) FROM viz.延误传播热力图
UNION ALL SELECT N'viz.服务质量分析', COUNT_BIG(*) FROM viz.服务质量分析
UNION ALL SELECT N'viz.达美航空行动清单', COUNT_BIG(*) FROM viz.达美航空行动清单
UNION ALL SELECT N'viz.机场维度', COUNT_BIG(*) FROM viz.机场维度;
GO

SELECT TOP (20)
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

SELECT TOP (20)
    *
FROM viz.达美航空行动清单
ORDER BY 月份 DESC, 月度风险排名;
GO
