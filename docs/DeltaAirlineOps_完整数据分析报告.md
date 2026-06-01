# Delta Air Lines 航空运营韧性分析报告

## 真实公开数据驱动的 SQL Server 与 Tableau 综合项目

**分析对象：** Delta Air Lines（`DL`）  
**分析周期：** `2023-01-01` 至 `2025-12-31`  
**技术栈：** Python、SQL Server、T-SQL、DBeaver、Tableau、Git  
**报告日期：** `2026-06-01`

---

## 1. 项目摘要

航空公司的运营质量不仅取决于航班总量，还受到机场资源、航线结构、天气冲击、前序航班传播和旅客服务质量的共同影响。本项目以 Delta Air Lines 为核心分析对象，基于美国政府官方公开数据构建企业级航空运营分析体系。

项目不是简单地对单张 CSV 做可视化，而是从原始文件下载开始，完成了数据校验、SQL Server 入库、中文主题层建模、Tableau 可视化表输出、仪表盘设计和业务结论提炼。分析体系采用 `raw -> mart -> viz` 三层结构：

- `raw`：保留原始航班、航线容量、服务质量、天气、机场坐标和公司事实数据。
- `mart`：围绕管理层总览、机场可靠性、航线风险、延误传播和服务质量建立中文主题表。
- `viz`：为 Tableau 提供字段友好的中文视图。

截至 `2025-12`，DL 当月计划航班为 `85,139` 班，实际执飞 `82,798` 班，取消 `2,341` 班，准点率为 `74.53%`，取消率为 `2.75%`，平均到达延误为 `20.26` 分钟。相较于 `2025-11`，准点率下降 `7.92` 个百分点，取消率上升 `1.05` 个百分点，表明当月运营韧性明显承压。

![五张仪表盘预览](../assets/dashboards/00_五张仪表盘联系表.png)

---

## 2. 业务问题

本项目围绕五类管理问题展开：

1. **管理层总览：** DL 的航班规模、准点率、取消率和平均延误如何变化？与 American、United、Southwest 相比处于什么位置？
2. **机场可靠性：** 哪些机场具有较高运营风险？哪些机场同时具有高风险和高业务量，应优先配置调度资源？
3. **航线优先级：** 哪些航线同时具有高客座率、高延误率、高取消率或较大的传播风险？
4. **延误传播：** 延误主要来自哪里？是否存在明显的星期和时段聚集特征？
5. **服务质量：** 托运行李和轮椅及代步设备异常率如何变化？DL 在重点航司中处于什么位置？

这些问题共同形成一个运营决策闭环：先发现异常，再判断异常规模，随后定位原因，最后生成行动清单。

---

## 3. 数据来源与覆盖范围

项目只使用官方公开数据，不使用模拟数据替代真实记录。

| 数据集 | 官方来源 | 时间范围 | 记录量 | 主要用途 |
|---|---|---:|---:|---|
| BTS 航班级准点数据 | [BTS On-Time Performance](https://www.transtats.bts.gov/TableInfo.asp?gnoyr_VQ=FGJ) | 2023-01 至 2025-12 | 20,928,579 | 准点率、取消率、延误原因、延误传播 |
| BTS T-100 国内航线容量 | [BTS T-100 Domestic Segment](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Nv4+Pn44vr45&gnoyr_VQ=FIM) | 2023 至 2025 | 1,317,476 | 旅客数、座位数、客座率 |
| BTS 服务质量 | [BTS Mishandled Baggage](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Zv5un0qyrq+Onttntr&gnoyr_VQ=GGD) | 2023 至 2025 | 672 | 行李与辅助设备异常率 |
| NOAA 机场天气 | [NOAA NCEI Daily Summaries](https://www.ncei.noaa.gov/access/services/data/v1) | 2023-01 至 2025-12 | 24,110 | 降水、降雪、大风、雾、雷暴 |
| FAA 机场设施坐标 | [FAA Aviation Facilities](https://catalog.data.gov/dataset/aviation-facilities-9c677) | 静态维度 | 19,445 | 机场经纬度、地图展示 |
| SEC 公司事实 | [SEC EDGAR API](https://www.sec.gov/edgar/sec-api-documentation) | 公司公开事实 | 4 家航司 | 管理层背景信息 |

原始文件总量约 `1.06 GB`，结构化记录超过 `2,229` 万条。完整数据清单见 [RAW_DATA_INVENTORY.md](RAW_DATA_INVENTORY.md)。

---

## 4. 数据架构与处理流程

```mermaid
flowchart TD
    A["官方公开数据下载"] --> B["文件校验与 SHA-256 清单"]
    B --> C["SQL Server raw 原始层"]
    C --> D["机场维度与航司中文维度"]
    D --> E["mart 中文主题层"]
    E --> F["viz Tableau 中文视图"]
    F --> G["Tableau 仪表盘"]
    F --> H["Python 静态导出"]
    H --> I["数据分析报告与 GitHub 项目"]
```

### 4.1 分层设计

| 层级 | 作用 | 示例 |
|---|---|---|
| `raw` | 保留原始字段，方便审计和重跑 | `raw.flight_operations`、`raw.route_capacity` |
| `mart` | 面向业务主题聚合和计算 | `mart.cn_executive_monthly`、`mart.cn_route_priority_monthly` |
| `viz` | 向 Tableau 暴露中文字段 | `viz.管理层总览`、`viz.航线网络与风险` |

### 4.2 中文 Tableau 视图

| Tableau 视图 | 行数 | 用途 |
|---|---:|---|
| `viz.管理层总览` | 528 | 航司月度 KPI 与重点航司对比 |
| `viz.机场可靠性地图` | 55,084 | 机场风险地图与天气冲击 |
| `viz.航线网络与风险` | 349,189 | 航线矩阵、航线网络和风险排名 |
| `viz.延误原因分析` | 2,640 | 延误原因堆叠图 |
| `viz.延误传播热力图` | 297,767 | 星期与计划出发时段热力图 |
| `viz.服务质量分析` | 672 | 异常行李率和辅助设备异常率 |
| `viz.达美航空行动清单` | 1,080 | DL 月度 Top 30 航线行动清单 |
| `viz.机场维度` | 362 | 机场坐标维度 |

---

## 5. SQL 建模与关键代码

本项目的 SQL 不是简单查询，而是用于构建主题层的可重复执行脚本。完整代码见 [10_create_tableau_marts_cn.sql](../sql/10_create_tableau_marts_cn.sql)。

### 5.1 管理层月度 KPI

准点率的分母使用实际执飞航班数，而取消率的分母使用计划航班总数。这样可以避免取消航班被错误计入准点率分母。

```sql
SELECT
    DATEFROMPARTS(f.[year], f.[month], 1) AS 月份,
    f.reporting_airline AS 航司代码,
    COUNT_BIG(*) AS 航班总数,
    SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END) AS 取消航班数,
    CAST(
        100.0 * SUM(
            CASE WHEN f.cancelled = 0
                   AND ISNULL(f.arr_del15, 0) = 0
                 THEN 1 ELSE 0 END
        )
        / NULLIF(SUM(CASE WHEN f.cancelled = 0 THEN 1 ELSE 0 END), 0)
        AS decimal(10, 2)
    ) AS 准点率百分比,
    CAST(
        100.0 * SUM(CASE WHEN f.cancelled = 1 THEN 1 ELSE 0 END)
        / NULLIF(COUNT_BIG(*), 0)
        AS decimal(10, 2)
    ) AS 取消率百分比
INTO mart.cn_executive_monthly
FROM raw.flight_operations AS f
GROUP BY DATEFROMPARTS(f.[year], f.[month], 1), f.reporting_airline;
```

### 5.2 机场天气聚合与可靠性评分

机场可靠性表把航班运行结果与 NOAA 日度天气聚合关联。风险评分由取消率、延误率和平均延误共同构成。

```sql
;WITH weather_monthly AS
(
    SELECT
        airport_iata AS 机场代码,
        DATEFROMPARTS(YEAR(weather_date), MONTH(weather_date), 1) AS 月份,
        SUM(CASE WHEN precipitation_inches > 0 THEN 1 ELSE 0 END) AS 降水天数,
        SUM(CASE WHEN snow_inches > 0 OR snow_depth_inches > 0 THEN 1 ELSE 0 END) AS 降雪天数,
        SUM(CASE WHEN avg_wind_speed_mph >= 15
                  OR fastest_2min_wind_mph >= 30
                  OR fastest_5sec_wind_mph >= 40 THEN 1 ELSE 0 END) AS 大风天数,
        SUM(CASE WHEN thunder_flag = 1 THEN 1 ELSE 0 END) AS 雷暴天数
    FROM raw.airport_weather_daily
    GROUP BY airport_iata, DATEFROMPARTS(YEAR(weather_date), MONTH(weather_date), 1)
)
SELECT
    f.origin AS 出发机场代码,
    COUNT_BIG(*) AS 航班总数,
    CAST(
        0.45 * 取消率百分比
      + 0.35 * 延误率百分比
      + 0.20 * 平均到达延误分钟数
        AS decimal(10, 2)
    ) AS 运营风险评分
FROM raw.flight_operations AS f
LEFT JOIN weather_monthly AS w
    ON w.机场代码 = f.origin;
```

### 5.3 航线容量关联与风险评分

航线风险不能只看延误。项目将 BTS 航班运行结果与 T-100 容量数据关联，引入旅客数、座位数和客座率。

```sql
CAST(100.0 * cp.旅客数 / NULLIF(cp.座位数, 0) AS decimal(10, 2))
    AS 客座率百分比,
CAST(
    0.40 * 延误率百分比
  + 0.30 * 取消率百分比
  + 0.20 * ISNULL(o.平均到达延误分钟数, 0)
  + 0.10 * LOG10(1.0 + o.航班总数)
    AS decimal(10, 2)
) AS 航线风险评分
```

该评分用于排序，不应被解释为统计意义上的违约概率。它是一种运营管理优先级分数，帮助管理层快速找到需要进一步排查的航线。

### 5.4 延误传播热力图

热力图按日期、航司、计划出发时段和星期聚合。通过观察风险从早到晚的抬升，可以判断前序航班传播是否显著。

```sql
SELECT
    flight_date AS 日期,
    reporting_airline AS 航司代码,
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
    COUNT_BIG(*) AS 航班总数,
    CAST(
        100.0 * SUM(CASE WHEN arr_del15 = 1 THEN 1 ELSE 0 END)
        / NULLIF(COUNT_BIG(*), 0)
        AS decimal(10, 2)
    ) AS 延误率百分比
INTO mart.cn_delay_propagation_heatmap
FROM raw.flight_operations
WHERE dep_time_blk IS NOT NULL
GROUP BY flight_date, reporting_airline, dep_time_blk, DATEPART(WEEKDAY, flight_date);
```

### 5.5 DL 行动清单

行动清单只保留 DL 每月航班总数不少于 `30` 的航线，并根据风险评分生成 Top 30 列表。随后通过延误分钟结构给出首要改善方向。

```sql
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
FROM ranked
WHERE 月度风险排名 <= 30;
```

---

## 6. 可视化分析与业务洞察

### 6.1 管理层总览

![管理层总览](../assets/dashboards/01_管理层总览.png)

#### 最新月份表现

| 指标 | DL 2025-12 |
|---|---:|
| 航班总数 | 85,139 |
| 实际执飞航班数 | 82,798 |
| 取消航班数 | 2,341 |
| 准点率 | 74.53% |
| 取消率 | 2.75% |
| 平均到达延误 | 20.26 分钟 |

#### 重点航司横向比较

| 航司 | 航班总数 | 准点率 | 取消率 | 平均到达延误 |
|---|---:|---:|---:|---:|
| United (`UA`) | 65,865 | 77.30% | 0.39% | 16.79 分钟 |
| Southwest (`WN`) | 118,075 | 75.43% | 0.55% | 14.29 分钟 |
| Delta (`DL`) | 85,139 | 74.53% | 2.75% | 20.26 分钟 |
| American (`AA`) | 79,859 | 73.66% | 0.49% | 21.59 分钟 |

#### 趋势判断

DL 在 `2025-12` 的准点率比 `2025-11` 下降 `7.92` 个百分点，比 `2024-12` 下降 `5.86` 个百分点。取消率比 `2025-11` 上升 `1.05` 个百分点，比 `2024-12` 上升 `2.67` 个百分点。

这说明 `2025-12` 不是普通波动，而是值得单独复盘的异常月份。管理层应把取消率上升和平均到达延误扩大作为同一问题处理，而不是拆成两个互不相关的指标。

### 6.2 机场可靠性地图

![机场可靠性地图](../assets/dashboards/02_机场可靠性地图.png)

风险排名需要结合航班规模解释。小样本机场可能出现极端风险值，但资源投入优先级未必最高。

#### 极端风险异常点

| 机场 | 航班总数 | 准点率 | 取消率 | 平均到达延误 | 风险评分 |
|---|---:|---:|---:|---:|---:|
| `FAI` | 31 | 40.74% | 12.90% | 101.11 分钟 | 41.48 |
| `TVC` | 31 | 48.39% | 0.00% | 58.74 分钟 | 29.81 |
| `ROC` | 88 | 50.60% | 5.68% | 43.10 分钟 | 26.99 |
| `EGE` | 24 | 54.17% | 0.00% | 44.33 分钟 | 24.91 |

这些机场适合进入异常复盘清单，但不应仅凭风险分决定大规模资源投入。

#### 高规模治理优先点

| 机场 | 航班总数 | 准点率 | 取消率 | 平均到达延误 | 风险评分 |
|---|---:|---:|---:|---:|---:|
| `ORD` | 758 | 54.72% | 5.01% | 37.82 分钟 | 24.45 |
| `LGA` | 2,583 | 60.98% | 7.43% | 30.31 分钟 | 21.59 |
| `DTW` | 4,936 | 63.21% | 2.25% | 28.11 分钟 | 19.09 |
| `MIA` | 1,068 | 67.44% | 3.65% | 29.32 分钟 | 18.25 |
| `JFK` | 2,639 | 67.08% | 4.93% | 25.49 分钟 | 18.00 |
| `MSP` | 5,203 | 64.91% | 2.29% | 24.87 分钟 | 17.88 |

`LGA` 的取消率达到 `7.43%`，且航班规模较大，是应优先建立专项监控的机场。`ORD` 的准点率仅 `54.72%`，同时存在 `16` 个降雪天和 `5` 个大风天，适合将天气预案与资源调度联动。

### 6.3 航线网络与风险

![航线网络与风险](../assets/dashboards/03_航线网络与风险.png)

#### Top 10 高风险航线

| 排名 | 航线 | 航班总数 | 客座率 | 延误率 | 取消率 | 风险评分 | 首要改善方向 |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | `FAI -> SEA` | 31 | 87.99% | 51.61% | 12.90% | 44.89 | 航司自身运营 |
| 2 | `MCI -> LGA` | 55 | 81.01% | 49.09% | 10.91% | 42.26 | 航司自身运营 |
| 3 | `DTW -> PDX` | 31 | 84.14% | 83.87% | 3.23% | 42.21 | 空管系统压力 |
| 4 | `SEA -> LIH` | 31 | 86.81% | 48.39% | 9.68% | 38.83 | 前序航班传播 |
| 5 | `MSP -> SJC` | 30 | 72.12% | 63.33% | 3.33% | 37.60 | 航司自身运营 |
| 6 | `JFK -> DFW` | 31 | 84.23% | 41.94% | 16.13% | 37.59 | 航司自身运营 |
| 7 | `LGA -> MCI` | 54 | 83.28% | 57.41% | 11.11% | 37.04 | 前序航班传播 |
| 8 | `CHS -> LGA` | 59 | 72.10% | 38.98% | 11.86% | 36.93 | 航司自身运营 |
| 9 | `DTW -> BUF` | 31 | 73.44% | 38.71% | 0.00% | 36.14 | 航司自身运营 |
| 10 | `SEA -> FAI` | 31 | 78.29% | 54.84% | 9.68% | 34.95 | 航司自身运营 |

`DTW -> PDX` 的延误率达到 `83.87%`，但取消率相对较低，且首要方向为“空管系统压力”。这类航线需要优化时刻安排和空管协同，而不是只增加备份机组。

`MCI -> LGA` 与 `LGA -> MCI` 同时进入高风险清单，说明问题可能不只出现在单一方向，而与 LGA 机场运行条件、轮转安排和前序航班传播共同相关。

在最新月份 Top 30 行动清单中：

- `16` 条航线的首要改善方向为“航司自身运营”。
- `7` 条航线的首要改善方向为“前序航班传播”。
- `6` 条航线的首要改善方向为“空管系统压力”。
- `1` 条航线的首要改善方向为“天气冲击”。

### 6.4 延误原因与传播热力图

![延误原因与传播](../assets/dashboards/04_延误原因与传播.png)

#### 延误原因占比

| 延误原因 | 延误分钟数 | 占比 |
|---|---:|---:|
| 航司自身原因 | 17,815,055 | 46.33% |
| 前序航班延误 | 11,424,616 | 29.71% |
| 空管系统原因 | 7,325,153 | 19.05% |
| 天气原因 | 1,862,194 | 4.84% |
| 安保原因 | 29,156 | 0.08% |

航司自身原因与前序航班传播合计占 `76.03%`。这意味着运营改善不能只关注天气预警，还需要更系统地优化轮转缓冲、晚间资源配置和异常恢复策略。

#### 高风险时段

| 计划出发时间段 | 航班总数 | 延误率 | 平均到达延误 |
|---|---:|---:|---:|
| `19:00-19:59` | 160,363 | 26.23% | 22.09 分钟 |
| `20:00-20:59` | 105,408 | 25.45% | 19.85 分钟 |
| `18:00-18:59` | 174,565 | 23.73% | 19.64 分钟 |
| `16:00-16:59` | 136,844 | 22.59% | 17.88 分钟 |
| `17:00-17:59` | 181,166 | 22.35% | 18.48 分钟 |

星期日晚间风险更加突出：

- 星期日 `19:00-19:59`：延误率 `30.88%`
- 星期日 `20:00-20:59`：延误率 `30.10%`
- 星期四 `19:00-19:59`：延误率 `28.11%`
- 星期五 `20:00-20:59`：延误率 `27.85%`

热力图呈现出明显的“从早到晚累积”特征。这与前序航班传播占比较高相互印证。

### 6.5 服务质量与行动清单

![服务质量与行动清单](../assets/dashboards/05_服务质量与行动清单.png)

#### 重点航司服务质量对比

| 航司 | 异常行李率（每千件） | 轮椅及代步设备异常率 |
|---|---:|---:|
| Southwest (`WN`) | 4.11 | 1.21% |
| Delta (`DL`) | 6.09 | 0.46% |
| American (`AA`) | 7.09 | 1.57% |
| United (`UA`) | 8.59 | 1.19% |

DL 的异常行李率高于 Southwest，但优于 American 和 United。轮椅及代步设备异常率为 `0.46%`，在四家重点航司中最低。服务质量页面的价值在于避免“只谈航班准点率”：运营质量还应覆盖旅客体验与特殊服务保障。

---

## 7. 行动建议

### 7.1 建立两级机场治理机制

将机场分为两类：

- **异常复盘池：** 关注 `FAI`、`TVC`、`ROC` 等高风险但低频机场，判断是否为季节性事件或小样本波动。
- **资源治理池：** 优先关注 `LGA`、`ORD`、`DTW`、`JFK`、`MSP` 等高规模机场，建立取消率、准点率和天气预案联动监控。

### 7.2 针对晚间传播性延误设置缓冲

在 `18:00` 至 `21:00` 尤其星期日晚间：

- 增加关键枢纽机场的备份机组和地面保障资源。
- 对高风险轮转链条设置更长缓冲时间。
- 将前序航班到达延误纳入后续航班动态预警。
- 对 `LGA` 相关高风险航线设置专项监控。

### 7.3 按原因治理 Top 30 航线

不建议对所有高风险航线使用同一套方案：

- “航司自身运营”航线重点检查排班、机务和地面周转。
- “前序航班传播”航线重点检查轮转链与时刻缓冲。
- “空管系统压力”航线重点检查时刻选择和机场协同。
- “天气冲击”航线重点检查季节性备降方案和旅客通知流程。

### 7.4 将旅客体验纳入运营复盘

DL 的辅助设备异常率表现较好，但异常行李率仍高于 Southwest。建议将机场、航线、航班波次和异常行李率进一步关联，判断行李问题是否集中于特定枢纽或晚间高风险波次。

---

## 8. Tableau 仪表盘设计

仪表盘采用深蓝、航空蓝、风险红和警示黄作为统一视觉语言。完整制作步骤见 [Tableau中文仪表盘制作指南.md](Tableau中文仪表盘制作指南.md)。

| 仪表盘 | 主要图表 | 核心筛选器 |
|---|---|---|
| 管理层总览 | KPI 卡片、航司对比条形图、月度趋势线 | 航司、月份 |
| 机场可靠性地图 | 机场气泡地图、风险排名、天气冲击条形图 | 航司、月份、机场 |
| 航线网络与风险 | 航线地图、风险矩阵、风险排名 | 航司、月份、航班总数 |
| 延误原因与传播 | 原因堆叠图、星期时段热力图、分时趋势 | 航司、月份 |
| 服务质量与行动清单 | 服务质量趋势、Top 10 行动表 | 航司、月份 |

---

## 9. 项目复现

### 9.1 下载原始数据

```powershell
python scripts/download_bts_ontime.py
python scripts/download_bts_supplementary.py
python scripts/download_noaa_weather.py
python scripts/download_faa_airports.py
python scripts/download_sec_financials.py
```

### 9.2 执行 SQL Server 脚本

```text
sql/01_create_database.sql
sql/10_create_tableau_marts_cn.sql
sql/11_validate_tableau_marts_cn.sql
sql/13_tableau_cn_quickstart.sql
```

### 9.3 导出 Tableau 中文 CSV

```powershell
python scripts/export_tableau_cn_csv.py
python scripts/validate_tableau_cn_exports.py
```

### 9.4 重新计算报告指标

```powershell
python scripts/build_report_metrics.py
```

---

## 10. 局限性与后续扩展

### 10.1 局限性

- 机场天气只覆盖 22 个主要机场，未覆盖所有支线机场。
- 风险评分用于管理优先级排序，不是因果模型，也不是统计预测概率。
- 高风险榜可能受到小样本波动影响，因此报告同时提供规模过滤后的机场清单。
- 本项目暂未将 SEC 财务指标直接纳入可视化页面，只作为后续管理层扩展方向。

### 10.2 后续扩展

- 使用滚动窗口建立航班取消和延误预测模型。
- 将机场天气预报接入实时预警。
- 构建航班轮转图，识别传播链上的关键节点。
- 增加航线收益、票价和成本数据，形成“运营风险 - 收益贡献”二维决策矩阵。
- 将 Tableau 仪表盘发布至 Tableau Public，并增加交互筛选和故事点。

---

## 11. 简历项目描述参考

**Delta Air Lines 航空运营韧性分析 | SQL Server + Tableau + Python**

- 基于 BTS、NOAA、FAA、SEC 官方公开数据构建航空运营分析项目，处理超过 `2,229` 万条结构化记录。
- 使用 SQL Server 设计 `raw -> mart -> viz` 分层模型，建立机场风险、航线风险、延误传播和服务质量主题表。
- 通过 Tableau 风格仪表盘识别 DL 在 `2025-12` 的准点率下降与取消率上升问题，并定位 `LGA`、`ORD` 等高规模风险机场。
- 发现航司自身原因与前序航班传播合计贡献 `76.03%` 的延误分钟，提出晚间轮转缓冲与原因分类治理方案。
- 输出可复现下载脚本、中文 SQL 脚本、仪表盘和完整分析报告。

---

## 12. 附录

### 12.1 关键文件

- [完整主题层 SQL](../sql/10_create_tableau_marts_cn.sql)
- [SQL Server 建库脚本](../sql/01_create_database.sql)
- [SQL 验证脚本](../sql/11_validate_tableau_marts_cn.sql)
- [Tableau 快速查询脚本](../sql/13_tableau_cn_quickstart.sql)
- [指标 JSON](../data/sample/analysis_metrics.json)
- [仪表盘 PDF](../assets/dashboards/DeltaAirlineOps_航空运营分析_仪表盘预览.pdf)

### 12.2 作者

GitHub: [lshike029-cyber](https://github.com/lshike029-cyber)

