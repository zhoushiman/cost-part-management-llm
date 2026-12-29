# 零件成本管理系统 · LLM 智能助手

**Cost Part Management with an LLM Assistant**  
基于 Streamlit + SQLAlchemy + SQLite 的零件主数据、BOM、成本核算原型；内置智谱 GLM-4-Flash 对话入口，可把当前零件、BOM 与成本快照作为上下文来回答问题。

> 这是原始项目的**公开脱敏整理版**：移除了源码中的硬编码 API Key，重建了合成演示数据库，并纳入整理阶段通过回归测试的成本引擎修复。不是生产级财务或 ERP 系统。

![成本分析界面 · 原始运行截图](docs/original_cost.png)

## 功能

| 模块 | 当前实现 |
|---|---|
| 配置数据管理 | 货币、计量单位、物料类型、区域的新增、编辑、删除、导入示例 CSV/XLSX |
| 零件管理 | 零件编码、名称、材料类型、重量、币种、自制/外购、成品/半成品/零件；搜索、筛选、分页、编辑、删除 |
| BOM 管理 | 父子零件、用量、损耗率、版本、生效日期；树形结构、循环引用检查、子件数量与层级统计 |
| 成本计算与分析 | 外购件单位成本、按 BOM 展开的多级产品成本、人工/制造/其他费用、成本构成图与明细图 |
| 元数据字典 | 展示 7 张表的结构、字段说明与主外键关系 |
| LLM 智能助手 | 将当前零件列表、BOM 层级、已保存成本拼成 system prompt，支持多轮对话、快捷提问；默认模型 `glm-4-flash` |

### 成本计算口径

外购件/终端零件：

```text
物料成本 = 采购价 + 运费 + 采购价 × 单品损耗率
总成本   = 物料成本 + 制造成本
```

自制件/成品（按 BOM 版本递归汇总）：

```text
物料成本 = Σ(子件已保存单位成本 × 用量 × (1 + BOM 行损耗率))
总成本   = 物料成本 + 人工费用 + 制造费用 + 其他费用
```

金额使用 Python `float`，适合管理原型演示，不等价于财务级十进制定点精度。

## 快速运行

需要 Python 3.10+。当前公开版在 Python 3.10、Streamlit 1.58.0、SQLAlchemy 2.0.51、pandas 2.3.3、Plotly 6.8.0 上验证。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 可选：启用云端 LLM 助手；不设置也能使用除模型回复外的管理功能
$env:ZHIPU_API_KEY = "你的智谱 API Key"

streamlit run app.py
```

浏览器打开终端显示的本地地址（通常为 `http://localhost:8501`）。仓库根目录的 `cost_management.db` 已带一套可直接浏览的合成演示数据。

### 配置 LLM 助手（不要把 Key 写进代码）

任选一种方式：

```powershell
# 方式一：当前终端会话环境变量
$env:ZHIPU_API_KEY = "你的智谱 API Key"
# 可选：$env:ZHIPU_MODEL = "glm-4-flash"
streamlit run app.py
```

或复制 `.streamlit/secrets.toml.example` 为 `.streamlit/secrets.toml`，填自己的 Key。该真实密钥文件已加入 `.gitignore`，不要提交。

未配置 Key 时，LLM 页面会提示如何配置；其他页面不依赖模型可正常打开。公开仓库不包含、不读取原项目里的旧 Key。

**数据隐私边界：** 使用云端模型时，`get_system_data_context()` 会把当前数据库中的零件名称、编码、BOM 与成本（最多 50 个零件、80 行 BOM）放进提示词发送给智谱 API。真实商业数据、个人信息或保密工艺不应直接用于该云端助手。原项目没有向量检索、引用溯源或输出质量评测，回答可能存在错误。

## 演示数据：RD-100 行星减速器

原始项目自带数据库含 `test2/car/lun` 等调试记录与孤立行，不适合直接做公开演示。整理版提供 [scripts/seed_demo.py](scripts/seed_demo.py)，从零生成 **12 个合成零件、12 条 BOM 关系（含 `1.0-试制` 版本）、12 条成本快照**：

- 成品：`RD-100 行星减速器总成`
- 二级组件：`ASM-PLANET 行星齿轮组件`、`ASM-IN-SHAFT 输入轴组件`
- 外购件：太阳轮、行星轮、行星轴、输入轴、油封、壳体、轴承、润滑油、螺栓
- 合成汇总结果：行星齿轮组件 **¥390.98**，输入轴组件 **¥91.08**，成品 **¥814.00**

这些名称、价格、人工、制造费用均为**演示造数**，不对应真实企业采购价，也不是原始报告里的经营数据。需重建演示库时运行：

```powershell
python scripts\seed_demo.py
```

脚本会覆盖仓库根目录的 `cost_management.db`，如已录入自己的数据请先备份。

## 原始运行截图

下面是整理前原环境实际运行留下的界面截图，示例数据库仍是原调试数据（`car`、`lun`、`test2`）；保留它们是作为功能存在和 LLM 曾真实返回过结果的证据，不是本次重新调用云模型的截图。

![BOM结构树 · 原始运行截图](docs/original_bom.png)

![LLM助手真实回答 · 原始运行截图](docs/original_llm.png)

原始截图中的回答示例为「列出所有零件及其成本」后返回 `test2 ¥6.60 / car ¥24.40 / lun ¥8.50`。这里只证明原始链路曾连通，**不构成回答准确率或成本计算正确性的证明**。

## 公开整理时修正了什么

### 1. 移除明文密钥并加固 LLM 页面

- 原始 `pages/llm_assistant.py` 含硬编码智谱 Key，公开副本已替换为环境变量 / `st.secrets` 读取；扫描确认公开源码中没有任何 Key 明文。
- 原始明文旧 Key 已由作者从智谱控制台撤销，并改用新 Key；仓库不保存 Key，也不要复用旧值。
- 修复上下文中不存在的 `BOM.parent_id`（模型真实字段为 `parent_part_id`）；否则顶层判定异常被静默吞掉，BOM 上下文会重复或缺失。
- 对话每次请求都重新读取当前数据库作为 system 上下文；聊天历史只保存用户/助手消息，不再持久化旧成本快照。
- 展示模型输出前执行 HTML 转义，消息中的换行转 `<br>`；API 异常只返回通用提示，不把请求异常明细显示到界面。
- 损耗率在提示中由小数转百分比；当前成本快照按 BOM `1.0` 版本取上下文，避免不同版本重复计入。

### 2. 成本引擎：从 6/15 提升到 15/15，再补齐数据完整性

原始成本引擎在隔离 SQLite 用例上只有 6 项通过、7 项断言失败、2 项异常。公开版采用整理阶段的修复，主要改动在 `cost_calculation.py`：

1. 父件递归不再把子件已保存的人工、制造与其他费用清零；外购子件的运费与制造费用保留。
2. `calculate_product_cost(..., version=...)` 真正按 BOM 版本筛选，不在同一张成本里混入其他版本用量。
3. 省略制造费用时不再访问不存在的 `Part.manufacturing_cost`，而是复用已保存的 `CostItem` 值，否则按 0。
4. `calculate_all_parts()` 复用父件已保存的人工/制造/其他费用参数。

例如单层样例按公式应为 `125 × 2 × 1.1 + 20 + 10 + 5 = 310.00`，原实现得到 `266.00`；修复版为 `310.00`。版本隔离样例只取 `2.0` 版应为 `660.00`，原实现混入 `1.0` 后得到 `791.00`。以上是整理阶段新增的 15 项黑盒测试得到的结果，不代表完整 Web 应用的缺陷已全部清零。

在第一次公开后的复查中又发现并修复了四类问题：

- **多版本 BOM 真正可用**：修正 `is_ancestor()` 的遍历方向。此前虽然重复检查加了版本号，但第二版仍会被误判为循环引用；现在同一父子件可在不同版本共存，真正的循环仍被拒绝。
- **删除保护与孤立记录**：SQLite 现在开启 `PRAGMA foreign_keys=ON`；被 BOM/成本引用的零件、被零件引用的货币/单位/物料类型不能删除（返回 `False`），界面显示删除失败，不会留下孤立记录。
- **父件重算自动刷新子树**：计算父件时递归刷新所有下级子件成本，同时保留子件已经保存的人工、制造、其他费用；子件涨价后无需手工逐个先算子件，父件不会继续使用过期快照。
- **禁止混合币种直接相加**：系统没有汇率表，发现父子币种不同时拒绝本次汇总并返回明确错误，不写入错误的总成本快照。需要统一币种后再计算。

### 3. 其他公开版修改

- `crud.create_bom` 的重复检查加入版本条件，并修正循环检测，允许同一对父子件存在于不同 BOM 版本；
- 修复未被页面调用但会抛出 `AttributeError` 的 `save_cost_item` 旧字段 `overhead_cost`，统一到 `CostItem` 的真实列；
- 元数据字典按实际模型更新了 `parts`、`boms`、`cost_items` 的字段；
- `database.py` 支持 `COST_DATABASE_URL`，SQLite 跨线程参数适配 Streamlit；
- 依赖显式加入 `requests`，将 Streamlit 的已弃用 `use_container_width` 替换为 `width` 参数。

## 验证

```powershell
python -m unittest discover -s tests -v
python scripts\smoke_test_app.py
```

- `tests/test_cost_engine.py`：21 项成本引擎与数据完整性用例，只使用临时 SQLite 库；覆盖外购件公式、父子成本快照、多级递归、版本隔离、重算刷新、真正的循环拒绝、跨币种拒绝、级联刷新和引用删除保护。
- `tests/test_repo_safety.py`：4 项安全检查与演示数据断言（无硬编码 Key、敏感文件忽略、合成演示 BOM 汇总、LLM 上下文字段/转义守卫）。
- `scripts/smoke_test_app.py`：Streamlit AppTest 加载 `home/config/parts/bom/cost/metadata/llm` 七个页面，公开整理时均无异常。

另外以桩响应检查过 LLM 请求构造：密钥只从环境读取、Authorization 使用 Bearer、system 上下文包含 12 个零件与多级 BOM、缺少密钥时不发网络请求。**未用旧 Key 请求云端，也没有进行 LLM 回答准确率评测。**

## 结构

```text
cost-part-management-llm/
├─ app.py                         # 首页与七模块导航
├─ database.py                    # 7 张表：配置 4 张 + parts/BOM/CostItem
├─ crud.py                        # 主数据与 BOM 操作
├─ cost_calculation.py            # 公开整理版成本引擎
├─ metadata.py                    # 与模型一致的数据字典
├─ pages/
│  ├─ config_management.py
│  ├─ part_management.py
│  ├─ bom_management.py
│  ├─ cost_analysis.py
│  ├─ metadata_viewer.py
│  └─ llm_assistant.py            # 已脱敏；环境变量 / secrets
├─ scripts/
│  ├─ seed_demo.py                # 合成演示库生成
│  └─ smoke_test_app.py           # 七页面加载冒烟
├─ tests/
│  ├─ test_cost_engine.py
│  └─ test_repo_safety.py
├─ import_examples/               # 原始配置导入示例
├─ docs/                          # 原始真实运行截图
├─ .streamlit/config.toml
├─ .streamlit/secrets.toml.example
├─ .env.example
├─ requirements.txt
└─ cost_management.db             # 合成演示库，可用 seed_demo.py 重建
```

## 已知边界

- 这是管理原型，不是生产系统：没有用户认证、角色权限、审计日志、并发控制、数据库迁移或备份恢复。
- 成本快照 `cost_items` 仍为每个零件一条最新记录；虽然计算可按 BOM 版本执行，但不同版本的成本结果不会同时存档，后算的版本会覆盖前一版本快照。完整多版本成本历史需要另建版本维度和迁移。
- 没有汇率换算：不同币种混在同一个 BOM 中会被拒绝汇总，目前只支持同一币种的产品成本树。
- LLM 是“把数据库文本上下文塞进 prompt”的直接调用，不是 RAG，不具备向量检索、工具调用、权限隔离或事实引用编号；示例价格对隐私敏感，请勿直接发真实敏感数据给第三方 API。
- 画面保留原始品牌文案与配色；功能代码用于学习与复现，业务造数仅用于演示。

---

公开整理：周诗漫 · 2026 · MIT License
