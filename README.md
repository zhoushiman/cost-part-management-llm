# 零件成本管理系统 · LLM 智能助手

**Cost Part Management with an LLM Assistant**  
基于 Streamlit + SQLAlchemy + SQLite 的零件主数据、BOM 与成本核算应用，内置智谱 GLM 对话助手，可结合当前零件、BOM 和成本数据回答成本分析问题。

面向制造企业的成本管理场景，系统覆盖基础配置、零件档案、物料清单、成本计算与分析、元数据字典和 LLM 智能助手，形成从主数据维护到成本结果解释的完整流程。

> 公开整理版：移除源码中的硬编码 API Key，内置一套可重建的合成演示数据，并纳入成本引擎与数据完整性的回归测试。开箱即可体验主要功能。

![成本分析界面](docs/original_cost.png)

## 主要功能

| 模块 | 实现内容 |
|---|---|
| 配置数据管理 | 货币、计量单位、物料类型、区域增删改，支持 CSV / XLSX 示例导入 |
| 零件管理 | 编码、名称、材料类型、重量、币种、自制/外购、成品/半成品/零件，支持搜索、筛选、分页、编辑、删除 |
| BOM 管理 | 父子零件、用量、损耗率、版本、生效日期，树形展示、循环引用检查、子件数量与层级统计 |
| 成本计算与分析 | 外购件单位成本、BOM 多级成本汇总、人工/制造/其他费用、成本构成环形图与明细柱状图 |
| 元数据字典 | 展示 7 张数据表的字段、类型、主外键与中文说明 |
| LLM 智能助手 | 将当前零件、BOM 层级与已保存成本作为上下文，支持多轮对话和快捷提问 |

## 快速运行

需要 Python 3.10+。当前版本在 Python 3.10、Streamlit 1.58.0、SQLAlchemy 2.0.51、pandas 2.3.3、Plotly 6.8.0 上验证。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开终端显示的地址（通常为 `http://localhost:8501`）。仓库根目录的 `cost_management.db` 已包含可直接体验的合成演示数据，默认模型页面为 `glm-4-flash`。

### 配置 LLM 助手

不要把 API Key 写入源码。任选一种本地配置方式：

```powershell
# 当前终端会话
$env:ZHIPU_API_KEY = "你的智谱 API Key"
# 可选：$env:ZHIPU_MODEL = "glm-4-flash"
streamlit run app.py
```

或复制 `.streamlit/secrets.toml.example` 为 `.streamlit/secrets.toml` 并填写 Key，该真实密钥文件已被 `.gitignore` 忽略。

未配置 Key 时，LLM 页面会给出配置提示，其余管理功能可正常使用。通过 `ZHIPU_MODEL`、`ZHIPU_API_URL` 可以切换支持的模型和兼容接口。

使用云端模型时，`get_system_data_context()` 会把当前数据库中的零件名称、编码、BOM 与成本（最多 50 个零件、80 行 BOM）发送给模型服务。请在非敏感的演示数据或已获授权的数据上使用。

## 成本计算口径

外购件 / 终端零件：

```text
物料成本 = 采购价 + 运费 + 采购价 × 单品损耗率
总成本   = 物料成本 + 制造成本
```

自制件 / 成品按 BOM 递归汇总：

```text
物料成本 = Σ(子件单位成本 × 用量 × (1 + BOM 行损耗率))
总成本   = 物料成本 + 人工费用 + 制造费用 + 其他费用
```

- 支持按 BOM 版本展开，不同版本分别计算。
- 重算父件时会递归刷新子件成本，并保留子件已保存的人工、制造、其他费用。
- 同一父子件可以出现在不同 BOM 版本中；系统会拒绝真正的循环引用。
- 当前没有汇率表，父子零件币种不同时拒绝汇总并提示统一币种。
- 金额采用 Python `float`，适合管理原型；财务级场景应升级 `Decimal` 与舍入规则。

## 合成演示数据：RD-100 行星减速器

仓库自带数据库为合成数据，不对应真实企业报价。运行 [scripts/seed_demo.py](scripts/seed_demo.py) 可重新生成：

- 12 个零件：成品、两级组件和 9 类外购件；
- 12 条 BOM 关系，含 `1.0` 与 `1.0-试制` 两个版本；
- 12 条成本快照：行星齿轮组件 **¥390.98**、输入轴组件 **¥91.08**、成品 **¥814.00**。

```powershell
python scripts\seed_demo.py
```

脚本会覆盖根目录的 `cost_management.db`；如已录入自己的数据请先备份。

## 工程加固与验证

### 成本引擎与数据完整性

- 成本引擎已通过 21 项隔离 SQLite 测试，覆盖外购件公式、父子成本快照、多级汇总、版本隔离、重算、批量入口、跨币种拒绝、循环引用与删除保护。
- 修正 `is_ancestor()` 的遍历方向，使多版本 BOM 可以正常新增同一父子件，同时仍能拒绝真正的循环。
- 开启 SQLite 外键约束；被 BOM/成本引用的零件、被零件引用的货币/单位/物料类型不能删除，界面显示删除失败，不产生孤立记录。
- `calculate_product_cost()` 现在会递归刷新子树并沿用子件已保存的费用参数；子件价格变化后，父件重算不会继续使用过期成本。
- LLM 上下文正确读取 `BOM.parent_part_id` 并按 `1.0` 版本取数；每次问答前刷新系统上下文。
- 聊天内容展示前执行 HTML 转义；API Key 仅从环境变量或本地 `st.secrets` 读取；请求异常不展示内部细节。

### 其他改进

- `database.py` 支持 `COST_DATABASE_URL`，SQLite 启用跨线程访问与外键约束。
- `crud.save_cost_item` 的旧字段已统一到 `CostItem` 的真实列；元数据字典与当前模型一致。
- 依赖列表显式包含 `requests`；Streamlit 控件使用当前推荐的 `width` 参数。
- 保留原始界面运行记录：[BOM 结构树](docs/original_bom.png)、[LLM 助手回答](docs/original_llm.png)。

### 运行测试

```powershell
python -m unittest discover -s tests -v
python scripts\smoke_test_app.py
```

- `tests/test_cost_engine.py`：21 项成本与数据完整性测试。
- `tests/test_repo_safety.py`：4 项仓库安全检查与演示数据断言。
- `scripts/smoke_test_app.py`：用 Streamlit AppTest 加载 7 个页面，均无异常。
- 共 **25 项测试通过**；另以桩响应验证 LLM 请求构造与缺少 Key 时的安全回退，未做回答质量评测。

## 当前定位与后续

当前版本定位为可运行、可测试的管理原型，适合学习展示、功能验证和二次开发。生产化可继续补充：

- 用户认证、角色权限、操作审计、数据库迁移与备份恢复；
- 按 BOM 版本保存历史成本快照，支持版本对比与审批留痕；
- 汇率换算、十进制金额与财务口径；
- 更完整的 CRUD、导入导出与端到端 UI 自动化测试，以及 LLM 回答评测。

## 仓库结构

```text
cost-part-management-llm/
├─ app.py                         # 首页与七模块导航
├─ database.py                    # 7 张表：配置 4 张 + parts / BOM / CostItem
├─ crud.py                        # 主数据与 BOM 操作
├─ cost_calculation.py            # 成本引擎
├─ metadata.py                    # 数据字典
├─ pages/
│  ├─ config_management.py        # 配置数据
│  ├─ part_management.py          # 零件管理
│  ├─ bom_management.py           # BOM 管理
│  ├─ cost_analysis.py            # 成本计算与分析
│  ├─ metadata_viewer.py          # 元数据字典
│  └─ llm_assistant.py            # LLM 智能助手
├─ scripts/
│  ├─ seed_demo.py                # 合成演示库生成
│  └─ smoke_test_app.py           # 七页面加载冒烟
├─ tests/
│  ├─ test_cost_engine.py
│  └─ test_repo_safety.py
├─ import_examples/               # 配置导入示例
├─ docs/                          # 界面截图
├─ .streamlit/config.toml
├─ .streamlit/secrets.toml.example
├─ .env.example
├─ requirements.txt
└─ cost_management.db             # 合成演示库，可用 seed_demo.py 重建
```

## 许可

代码采用 MIT License。第三方依赖与模型服务遵循各自许可和使用条款。

---

作者：周诗漫 · 2026
