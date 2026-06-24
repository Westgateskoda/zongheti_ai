# 🏟️ 体育综合体资产盘活投资决策系统

基于 **CrewAI** 多智能体协作的漏斗式投资决策辅助工具，帮助业务团队高效完成体育综合体项目的资料收集、初筛、深度研判、辩论和终判。

---

## 🚀 快速开始

### 1. 安装依赖

```bash
cd zongheti_ai
poetry install
```

### 2. 配置环境（可选，默认 Mock 免配置）

```bash
cp .env.example .env
# 编辑 .env 切换 LLM 提供商（openai / ollama / mock）
```

### 3. 运行

**CLI 模式**（终端）：
```bash
poetry run zongheti-ai run "XX市体育中心，建筑面积3万㎡，闲置中"
# 或从文件读取
poetry run zongheti-ai run -f project_description.txt
# 查看历史
poetry run zongheti-ai status
```

**Streamlit Web UI**（浏览器）：
```bash
poetry run streamlit run streamlit_app.py
```

---

## 📂 项目结构

```
zongheti_ai/
├── main.py                  # CLI 入口 (Typer)
├── streamlit_app.py         # Streamlit Web UI 入口
├── zongheti_ai/
│   ├── config.py            # 全局配置 (pydantic-settings)
│   ├── llm/                 # LLM 工厂 (mock/openai/ollama)
│   ├── models/              # Pydantic 数据模型
│   ├── yaml_loader/         # YAML → Agent/Task 动态工厂
│   ├── flow/                # 漏斗流程引擎
│   │   ├── engine.py        # 5 阶段编排器
│   │   └── redline_router.py # 红灯阈值路由
│   ├── tools/               # 确定性计算工具
│   │   ├── financial_calc_tool.py  # IRR/NPV/ROE
│   │   ├── conflict_checker.py     # 跨岗冲突检测
│   │   └── file_upload_parser.py   # PDF/Excel 解析
│   └── ui/                  # Streamlit 页面组件
├── config/
│   ├── business_line.yaml   # 产业切换配置
│   ├── sports_complex/      # 体育综合体（默认）
│   │   ├── agents.yaml      # 12 Agent 定义
│   │   ├── tasks.yaml       # 全流程 Task 定义
│   │   └── redlines.yaml    # 红灯阈值
│   ├── ai_complex/          # AI 综合体（扩展模板）
│   └── wellness_complex/    # 康养综合体（扩展模板）
├── knowledge/
│   └── sports_complex/      # 12 个角色私有知识库目录
└── outputs/                 # 运行产出
    ├── dossiers/
    ├── screening/
    ├── deep_dive/
    ├── debates/
    └── decisions/
```

---

## 🔄 流程架构（漏斗模型）

```
用户输入项目信息
    │
阶段1: 前期拓展（单 Agent）→ ProjectDossier
    │
阶段2: 初筛（3 Agent 并行）
    ├── 权属尽调员
    ├── 政策规划筛查员
    └── 市场风险分析师
    │
    ▼ 任一红灯 → 淘汰
通过初筛
    │
阶段3: 深度研判（7 Agent 串行）
    ├── 盘活策划师
    ├── 改造设计师
    ├── 招商运营预测师
    ├── 经济模型分析师
    ├── 投资测算师
    ├── 法务合规审查员
    └── 税务融资顾问
    │
阶段4: 投决会辩论（投决委主席）
    │
阶段5: 人类终判（human_input）
    ├── 批准
    ├── 驳回
    └── 附条件通过
```

---

## 🛠️ 业务专家操作指南

### 修改 Agent 角色文案

直接编辑 [`config/sports_complex/agents.yaml`](config/sports_complex/agents.yaml) 中的 `backstory` 字段：

```yaml
- role: "盘活策划师"
  goal: "提出具体的体育综合体盘活方向"
  backstory: >
    你是一位体育商业策划总监…  # ← 改成你自己的话
```

### 调整红灯阈值

编辑 [`config/sports_complex/redlines.yaml`](config/sports_complex/redlines.yaml)：

```yaml
redlines:
  due_diligence:
    red:
      - "权属文件严重缺失"  # ← 按需增删
```

### 添加知识库文件

将 `.txt` 或 `.md` 文件放入 `knowledge/sports_complex/{角色目录}/`，系统自动向量化加载：

| 角色 | 目录 |
|------|------|
| 前期拓展经理 | [`knowledge/sports_complex/sourcing/`](knowledge/sports_complex/sourcing/) |
| 权属尽调员 | [`knowledge/sports_complex/due_diligence/`](knowledge/sports_complex/due_diligence/) |
| 盘活策划师 | [`knowledge/sports_complex/revitalization/`](knowledge/sports_complex/revitalization/) |
| … | … |

### 切换产业方向

修改 [`config/business_line.yaml`](config/business_line.yaml)：

```yaml
industry: "sports_complex"  # 改为 ai_complex 或 wellness_complex
```

重启系统即可，无需改任何代码。

### 新增产业方向（5 步，无需编码）

1. 复制 `config/sports_complex/` → `config/new_industry/`
2. 修改 `agents.yaml` 中的角色文案
3. 替换 `knowledge/new_industry/` 下的知识库文件
4. 调整 `redlines.yaml` 中的阈值
5. 在 `business_line.yaml` 的 `display_names` 中添加新选项

---

## 🔧 技术栈

| 组件 | 技术 |
|------|------|
| Agent 框架 | CrewAI ^0.100.0 |
| LLM | Mock / OpenAI 兼容 / Ollama |
| CLI | Typer + Rich |
| Web UI | Streamlit |
| 数据校验 | Pydantic v2 |
| 配置 | YAML + pydantic-settings |
| 项目管理 | Poetry |

---

## 📄 许可

内部使用，基于开源组件构建。