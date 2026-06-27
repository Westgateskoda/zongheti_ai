"""YAML 加载器：从 config/{industry}/agents.yaml 和 tasks.yaml 动态创建 CrewAI Agent/Task。

业务专家修改 YAML 即可改变 Agent 角色和任务流程，无需写 Python 代码。
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml
from crewai import Agent, Crew, Process, Task
from crewai.knowledge.source.string_knowledge_source import StringKnowledgeSource

from zongheti_ai.config import settings
from zongheti_ai.llm.base import get_llm


# ── 角色 → 知识库目录映射 ──
ROLE_KNOWLEDGE_MAP: dict[str, str] = {
    "前期拓展经理": "sourcing",
    "权属尽调员": "due_diligence",
    "政策规划筛查员": "policy_screening",
    "市场风险分析师": "market_risk",
    "盘活策划师": "revitalization",
    "改造设计师": "design",
    "招商运营预测师": "leasing",
    "经济模型分析师": "econ_model",
    "投资测算师": "investment",
    "法务合规审查员": "legal",
    "税务融资顾问": "tax_finance",
    "投决委主席": "committee",
}


def _load_business_line() -> str:
    """读取 business_line.yaml 获取当前产业方向。"""
    path = settings.project_root / "config" / "business_line.yaml"
    if not path.exists():
        raise FileNotFoundError(f"产业配置文件不存在: {path}")
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["industry"]


def _load_yaml(filename: str, industry: str) -> dict:
    """加载指定产业方向下的 YAML 配置文件。"""
    path = settings.project_root / "config" / industry / filename
    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_knowledge_sources(role: str, industry: str) -> list[StringKnowledgeSource]:
    """加载指定 Agent 的私有知识库目录下的文本文件。

    遍历 knowledge/{industry}/{role_dir}/ 目录，将 .txt/.md 文件内容
    作为 StringKnowledgeSource 返回，供 CrewAI Knowledge 系统自动向量化。
    """
    role_dir = ROLE_KNOWLEDGE_MAP.get(role)
    if not role_dir:
        return []

    knowledge_dir = settings.project_root / "knowledge" / industry / role_dir
    if not knowledge_dir.exists():
        return []

    sources: list[StringKnowledgeSource] = []
    for ext in ("*.txt", "*.md"):
        for file_path in knowledge_dir.rglob(ext):
            try:
                content = file_path.read_text(encoding="utf-8")
                if content.strip():
                    sources.append(
                        StringKnowledgeSource(
                            content=content,
                            metadata={"source_file": str(file_path.name)},
                        )
                    )
            except Exception:
                continue

    return sources


def create_agents(industry: str | None = None) -> list[Agent]:
    """从 agents.yaml 动态创建所有 Agent 实例。

    参数:
        industry: 产业方向，默认从 business_line.yaml 读取

    返回:
        按 agents.yaml 顺序排列的 Agent 列表
    """
    if industry is None:
        industry = _load_business_line()

    agents_config = _load_yaml("agents.yaml", industry)
    agents: list[Agent] = []

    for agent_cfg in agents_config.get("agents", []):
        role = agent_cfg["role"]
        knowledge_sources = _load_knowledge_sources(role, industry)

        agent = Agent(
            role=role,
            goal=agent_cfg.get("goal", ""),
            backstory=agent_cfg.get("backstory", ""),
            llm=get_llm(role=role),
            verbose=agent_cfg.get("verbose", True),
            allow_delegation=agent_cfg.get("allow_delegation", False),
            # 知识库：如果存在知识来源则绑定
            **({"knowledge_sources": knowledge_sources} if knowledge_sources else {}),
        )
        agents.append(agent)

    return agents


def create_tasks(
    agents: list[Agent], industry: str | None = None
) -> dict[str, Task]:
    """从 tasks.yaml 动态创建所有 Task 实例，自动解析 context 依赖。

    参数:
        agents: create_agents() 返回的 Agent 列表
        industry: 产业方向，默认从 business_line.yaml 读取

    返回:
        {task_name: Task} 字典，按 tasks.yaml 定义的名称索引
    """
    if industry is None:
        industry = _load_business_line()

    tasks_config = _load_yaml("tasks.yaml", industry)

    # 构建 Agent 名称 → Agent 实例映射
    agent_map: dict[str, Agent] = {a.role: a for a in agents}

    # 第一遍：创建所有 Task（不含 context）
    task_map: dict[str, Task] = {}
    for task_cfg in tasks_config.get("tasks", []):
        agent_role = task_cfg["agent"]
        agent = agent_map.get(agent_role)
        if agent is None:
            raise ValueError(f"Task '{task_cfg['name']}' 引用了不存在的 Agent: {agent_role}")

        task = Task(
            description=task_cfg.get("description", ""),
            expected_output=task_cfg.get("expected_output", ""),
            agent=agent,
            human_input=task_cfg.get("human_input", False),
        )
        task_map[task_cfg["name"]] = task

    # 第二遍：解析 context 依赖
    for task_cfg in tasks_config.get("tasks", []):
        context_names = task_cfg.get("context", [])
        if context_names:
            context_tasks: list[Task] = []
            for name in context_names:
                if name not in task_map:
                    raise ValueError(
                        f"Task '{task_cfg['name']}' 的 context 引用了不存在的 Task: {name}"
                    )
                context_tasks.append(task_map[name])
            task_map[task_cfg["name"]].context = context_tasks if context_tasks else None

    return task_map


def build_crew(
    agent_names: list[str],
    task_names: list[str],
    agents: list[Agent],
    task_map: dict[str, Task],
    process: Process = Process.sequential,
) -> Crew:
    """构建一个 Crew：从 agents 和 task_map 中按名称选取。

    参数:
        agent_names: 需要参与该 Crew 的 Agent 角色名列表
        task_names: 需要执行的 Task 名称列表
        agents: 全部 Agent 列表
        task_map: 全部 Task 映射
        process: 执行模式（sequential 或 hierarchical）

    返回:
        配置好的 Crew 实例
    """
    selected_agents = [a for a in agents if a.role in agent_names]
    selected_tasks = [task_map[name] for name in task_names if name in task_map]

    return Crew(
        agents=selected_agents,
        tasks=selected_tasks,
        process=process,
        verbose=True,
    )


def load_redlines(industry: str | None = None) -> dict:
    """加载红灯阈值配置。

    返回格式: {维度名: 红灯判定规则文本}
    """
    if industry is None:
        industry = _load_business_line()

    config = _load_yaml("redlines.yaml", industry)
    return config.get("redlines", {})