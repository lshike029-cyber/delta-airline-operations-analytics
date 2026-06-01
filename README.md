# Delta Air Lines 航空运营韧性分析

基于美国政府公开数据构建的企业级航空运营分析项目。项目围绕 Delta Air Lines（`DL`）展开，通过 SQL Server 完成数据下载、入库、清洗、建模和中文可视化表输出，并使用 Tableau 风格仪表盘展示运营表现、机场风险、航线优先级、延误传播和服务质量。

![五张仪表盘预览](assets/dashboards/00_五张仪表盘联系表.png)

## 项目亮点

- 使用 BTS、NOAA、FAA 和 SEC 官方公开数据，不使用模拟数据替代真实运营记录。
- 核心分析周期为 `2023-01-01` 至 `2025-12-31`，原始结构化记录超过 `2,229` 万条。
- 使用 SQL Server 建立 `raw -> mart -> viz` 分层，输出 8 张中文 Tableau 可视化表。
- 将航班运行、航线容量、机场坐标和天气数据关联，建立机场风险评分与航线风险评分。
- 输出 5 张可视化仪表盘、完整中文分析报告、SQL 脚本和可复现下载脚本。

## 核心结论

截至 `2025-12`，Delta Air Lines 当月计划航班为 `85,139` 班，准点率为 `74.53%`，取消率为 `2.75%`。与 `2025-11` 相比，准点率下降 `7.92` 个百分点，取消率上升 `1.05` 个百分点。

长期延误原因中，航司自身原因占 `46.33%`，前序航班传播占 `29.71%`。两者合计超过 `76%`，说明减少传播性延误比单纯归因于天气更具有管理价值。

机场层面需要区分小样本异常点与高规模治理点。`FAI` 风险最高，但仅有 `31` 班；`LGA` 和 `ORD` 同时具有较高风险和较大航班规模，更适合优先投入调度资源。

## 仪表盘

| 页面 | 回答的问题 |
|---|---|
| [管理层总览](assets/dashboards/01_管理层总览.png) | DL 整体运营表现如何？与重点航司相比处于什么位置？ |
| [机场可靠性地图](assets/dashboards/02_机场可靠性地图.png) | 哪些机场同时具有较高业务量和较高运营风险？ |
| [航线网络与风险](assets/dashboards/03_航线网络与风险.png) | 哪些航线值得优先投入调度资源？ |
| [延误原因与传播](assets/dashboards/04_延误原因与传播.png) | 延误从哪里产生？哪些出发时段最容易形成传播效应？ |
| [服务质量与行动清单](assets/dashboards/05_服务质量与行动清单.png) | 旅客体验如何变化？DL 应优先改善哪些航线？ |

完整仪表盘 PDF：[DeltaAirlineOps 航空运营分析仪表盘预览](assets/dashboards/DeltaAirlineOps_航空运营分析_仪表盘预览.pdf)

## 技术栈

`Python` · `SQL Server` · `T-SQL` · `DBeaver` · `Tableau` · `Git`

## 数据架构

```mermaid
flowchart LR
    A["BTS 航班运行数据"] --> R["raw 原始层"]
    B["BTS 航线容量与服务质量"] --> R
    C["NOAA 机场天气"] --> R
    D["FAA 机场坐标"] --> R
    E["SEC 公司事实"] --> R
    R --> M["mart 中文主题层"]
    M --> V["viz Tableau 中文视图"]
    V --> T["Tableau 仪表盘"]
    V --> P["Python 静态导出与报告"]
```

## 仓库结构

```text
.
|-- assets/dashboards/        # 高清仪表盘 PNG 与合并 PDF
|-- data/sample/              # 可公开上传的轻量抽样结果与指标 JSON
|-- docs/                     # 完整分析报告、数据清单、Tableau 制作指南
|-- scripts/                  # 下载、导出、校验与报告指标生成脚本
|-- sql/                      # SQL Server 建库、主题层、视图与验证脚本
`-- output/pdf/               # 完整报告 PDF
```

## 阅读顺序

1. 查看 [完整数据分析报告](docs/DeltaAirlineOps_完整数据分析报告.md)。
2. 下载 [正式 PDF 报告](output/pdf/DeltaAirlineOps_完整数据分析报告.pdf) 或 [DOCX 报告](docs/DeltaAirlineOps_完整数据分析报告.docx)。
3. 查看 [核心主题层 SQL](sql/10_create_tableau_marts_cn.sql)。
4. 查看 [Tableau 中文仪表盘制作指南](docs/Tableau中文仪表盘制作指南.md)。
5. 查看 [原始数据清单](docs/RAW_DATA_INVENTORY.md)。

## 数据说明

GitHub 仓库不上传 1GB 以上原始文件，也不上传本地 SQL Server 数据库文件。`data/sample` 中保留轻量抽样结果，原始数据可通过 `scripts` 中的下载脚本从官方来源重新获取。

## 作者

GitHub: [lshike029-cyber](https://github.com/lshike029-cyber)
