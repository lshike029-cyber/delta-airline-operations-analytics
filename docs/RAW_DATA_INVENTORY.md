# Delta Air Lines 运营韧性分析：原始数据清单

## 数据范围

- 核心分析周期：2023-01-01 至 2025-12-31
- 原始数据目录：`data/raw`
- 原始文件总体积：约 1.06 GB
- 已下载的结构化记录：超过 2229 万条
- 数据原则：核心业务数据均来自美国政府官方公开来源，不使用模拟数据替代真实运营记录。

## 1. BTS 航班级准点数据

- 官方来源：[BTS TranStats On-Time Performance](https://www.transtats.bts.gov/TableInfo.asp?gnoyr_VQ=FGJ)
- 本地目录：`data/raw/bts_ontime`
- 时间范围：2023-01 至 2025-12
- 文件数量：36 个按月压缩包，另有 1 个校验清单
- 总记录数：20,928,579
- 压缩后体积：约 0.98 GB
- 主要字段：航司、航班号、出发与到达机场、计划与实际起降时间、延误分钟数、取消、备降、航程，以及航司延误、天气延误、国家航空系统延误、安全延误和前序飞机延误。
- 用途：构建 `fact_flight_operations` 核心事实表，支持准点率、取消率、延误原因和延误传播分析。
- 完整性：36 个 ZIP 均通过解压测试，并记录 SHA-256。

## 2. BTS T-100 国内航线容量数据

- 官方来源：[BTS TranStats T-100 Domestic Segment](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Nv4+Pn44vr45&gnoyr_VQ=FIM)
- 本地目录：`data/raw/bts_capacity`
- 时间范围：2023 至 2025
- 文件数量：3 个年度压缩包，另有 1 个校验清单
- 总记录数：1,317,476
- 主要字段：航司、出发机场、到达机场、执飞班次、计划班次、座位数、旅客数、距离和机型。
- 用途：构建 `fact_route_capacity_monthly`，分析航线业务量、容量压力和客座率。

## 3. BTS 行李与轮椅服务质量数据

- 官方来源：[BTS TranStats Mishandled Baggage](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Zv5un0qyrq+Onttntr&gnoyr_VQ=GGD)
- 本地目录：`data/raw/bts_service_quality`
- 时间范围：2023 至 2025
- 文件数量：3 个年度压缩包，另有 1 个校验清单
- 总记录数：672
- 主要字段：航司、月份、旅客数、托运行李数、异常行李数、托运轮椅与代步设备数、异常辅助设备数。
- 用途：构建 `fact_service_quality_monthly`，支持服务质量管理页面。

## 4. NOAA 主要机场日度天气

- 官方来源：[NOAA NCEI Daily Summaries](https://www.ncei.noaa.gov/access/services/data/v1)
- 本地目录：`data/raw/noaa_weather`
- 时间范围：2023-01-01 至 2025-12-31
- 机场数量：22 个
- 总记录数：24,110
- 覆盖机场：ATL、BOS、CLT、DEN、DFW、DTW、EWR、IAD、IAH、JFK、LAS、LAX、LGA、MCO、MIA、MSP、ORD、PHX、SEA、SFO、SLC、DCA。
- 主要字段：降水、降雪、平均温度、最高与最低温度、风速和天气事件标记。
- 用途：构建 `fact_airport_weather_daily`，区分外部天气冲击和航空公司自身运营问题。
- 备注：SLC 在 NOAA 原始数据中缺少 2 个日度记录，后续 SQL 清洗时保留缺失标记。

## 5. FAA / NTAD 机场设施坐标

- 官方来源：[FAA Airports GIS Service](https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_Aviation_Facilities/FeatureServer/0)
- 数据说明：[Data.gov Aviation Facilities](https://catalog.data.gov/dataset/aviation-facilities-9c677)
- 本地目录：`data/raw/reference`
- 设施点数量：19,445
- 文件格式：原始 GeoJSON 和 Tableau 友好的 CSV
- 用途：构建机场维度表，为 Tableau 的机场点位地图和航线连线图提供经纬度。

## 6. SEC 航司财务事实数据

- 官方来源：[SEC EDGAR Company Facts API](https://www.sec.gov/edgar/sec-api-documentation)
- 本地目录：`data/raw/sec_financials`
- 公司：Delta Air Lines (`DAL`)、American Airlines (`AAL`)、United Airlines (`UAL`)、Southwest Airlines (`LUV`)
- 文件格式：4 个原始 JSON，另有 1 个校验清单
- 用途：提取季度收入、营业费用、燃油费用等管理层背景指标，为运营分析提供财务语境。

## 可重复运行的下载脚本

- `scripts/download_bts_ontime.py`
- `scripts/download_bts_supplementary.py`
- `scripts/download_noaa_weather.py`
- `scripts/download_faa_airports.py`
- `scripts/download_sec_financials.py`

下载脚本保留了官方来源地址，并为主要文件生成 SHA-256 清单。下一阶段将建立 PostgreSQL 兼容的数据建模和清洗脚本。
