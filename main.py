"""CLI 入口 — 基于 Typer + Rich 的终端界面。

用法:
    zongheti-ai run "XX市体育中心，3万㎡，闲置中"
    zongheti-ai run -f project.txt
    zongheti-ai status
"""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from zongheti_ai.config import settings
from zongheti_ai.flow.engine import FlowEngine

app = typer.Typer(
    name="zongheti-ai",
    help="体育综合体资产盘活投资决策系统",
    add_completion=False,
)
console = Console()


# ═══════════════════════════════════════════════════════════
# Rich 回调实现
# ═══════════════════════════════════════════════════════════

class RichCallbacks:
    """将 Flow Engine 回调映射为 Rich 终端输出。"""

    def on_phase_start(self, phase_name: str, description: str) -> None:
        console.print()
        console.rule(f"[bold cyan]📌 阶段: {phase_name}[/bold cyan]")
        console.print(f"[dim]{description}[/dim]")

    def on_phase_end(self, phase_name: str, result: object | None) -> None:
        if phase_name == "前期拓展" and result:
            from zongheti_ai.models.dossier import ProjectDossier

            if isinstance(result, ProjectDossier):
                table = Table(title="📋 项目档案", box=box.ROUNDED)
                table.add_column("字段", style="cyan")
                table.add_column("值", style="green")
                table.add_row("项目名称", result.project_name)
                table.add_row("地址", result.address or "-")
                table.add_row("建筑面积", f"{result.building_area_sqm} ㎡" if result.building_area_sqm else "-")
                table.add_row("土地性质", result.land_use_type or "-")
                table.add_row("现状用途", result.current_status or "-")
                table.add_row("权属情况", result.ownership or "-")
                table.add_row("政策窗口", result.policy_window or "-")
                console.print(table)

        elif phase_name == "初筛" and result:
            from zongheti_ai.models.screening import ScreeningDecision

            if isinstance(result, ScreeningDecision):
                color = "green" if result.passed else "red"
                verdict = "✅ 通过" if result.passed else "❌ 淘汰"
                console.print(Panel(
                    f"[bold {color}]{verdict}[/bold {color}]\n{result.summary}",
                    title="初筛结果",
                ))
                if not result.passed:
                    console.print(f"[red]淘汰原因: {result.rejection_reason}[/red]")

        elif phase_name == "投决会辩论" and result:
            from zongheti_ai.models.debate import DebateMemo

            if isinstance(result, DebateMemo):
                table = Table(title="🏛️ 投决会辩论纪要", box=box.ROUNDED)
                table.add_column("指标", style="cyan")
                table.add_column("值", style="yellow")
                table.add_row("共识度", f"{result.consensus_score:.0%}")
                table.add_row("假设一致性", f"{result.assumptions_consistency:.0%}")
                table.add_row("冲突数", str(len(result.conflicts)))
                table.add_row("未决议题数", str(len(result.unresolved_issues)))
                table.add_row("投决委建议", result.recommendation)
                console.print(table)

                if result.conflicts:
                    console.print("\n[bold red]⚠️ 争议点:[/bold red]")
                    for c in result.conflicts:
                        console.print(f"  • [yellow]{c.topic}[/yellow]")
                        console.print(f"    {c.agent_a}")
                        console.print(f"    vs {c.agent_b}")

        elif phase_name == "人类终判" and result:
            from zongheti_ai.models.decision import FinalDecision

            if isinstance(result, FinalDecision):
                verdict_map = {
                    "批准": "green",
                    "驳回": "red",
                    "附条件通过": "yellow",
                }
                color = verdict_map.get(result.verdict.value, "white")
                console.print(Panel(
                    f"[bold {color}]🔨 最终判定: {result.verdict.value}[/bold {color}]\n"
                    f"决策人: {result.decided_by}\n"
                    f"报告路径: {result.decision_path}",
                    title="投决结果",
                ))

    def on_progress(self, agent_name: str, message: str) -> None:
        console.print(f"  [dim][{agent_name}][/dim] {message}")

    def on_human_input_required(self, prompt: str, context: dict) -> str:
        console.print()
        console.print(Panel(prompt, title="[bold magenta]👨‍💼 请做最终判定[/bold magenta]"))
        console.print()

        while True:
            choice = typer.prompt(
                "请输入判定 (approve / reject / conditional)",
                default="conditional",
            ).strip().lower()

            if choice in ("approve", "reject", "conditional"):
                if choice == "conditional":
                    conditions = typer.prompt(
                        "附加条件（可选，逗号分隔）",
                        default="",
                    )
                    if conditions.strip():
                        console.print(f"[yellow]附加条件: {conditions}[/yellow]")
                return choice

            console.print("[red]无效输入，请输入 approve / reject / conditional[/red]")


# ═══════════════════════════════════════════════════════════
# 命令
# ═══════════════════════════════════════════════════════════

@app.command()
def run(
    command: str = typer.Argument(
        default="",
        help="项目描述，例如「XX市体育中心，3万㎡，闲置中」",
    ),
    file: str = typer.Option(
        "",
        "--file", "-f",
        help="从文件读取项目描述（与 command 二选一；同时指定时文件优先）",
    ),
):
    """执行一次完整的资产盘活投资决策流程。

    支持两种输入方式：
    1. 命令行直接输入: zongheti-ai run "XX市体育中心，3万㎡"
    2. 从文件读取: zongheti-ai run -f project_description.txt
    """
    # ── 解析输入 ──
    if file:
        path = Path(file)
        if not path.exists():
            console.print(f"[red]❌ 文件不存在: {file}[/red]")
            raise typer.Exit(code=1)
        command = path.read_text(encoding="utf-8").strip()
        if not command:
            console.print(f"[red]❌ 文件为空: {file}[/red]")
            raise typer.Exit(code=1)
        console.print(f"[dim]📄 从文件读取项目描述: {file} ({len(command)} 字符)[/dim]")
    elif not command:
        console.print()
        console.print("[bold cyan]💡 请输入项目描述[/bold cyan]")
        console.print("[dim]例如: XX市体育中心，建筑面积3万㎡，原全民健身中心，现闲置，位于市中心[/dim]")
        console.print()
        command = input("项目描述: ").strip()
        if not command:
            console.print("[red]❌ 输入为空，已取消[/red]")
            raise typer.Exit(code=1)

    console.print(f"\n[bold cyan]🏟️ 体育综合体资产盘活投资决策系统[/bold cyan]")
    console.print(f"[dim]LLM 提供商: {settings.LLM_PROVIDER}[/dim]")
    console.print(f"[dim]产业方向: 体育综合体[/dim]")

    # ── 执行流程 ──
    callbacks = RichCallbacks()
    engine = FlowEngine(callbacks=callbacks)

    try:
        decision = engine.run(command)
        console.print()
        console.print(f"[bold green]✅ 流程完成[/bold green]")
        console.print(f"[dim]最终报告: {decision.decision_path}[/dim]")
    except Exception as e:
        console.print(f"\n[red]❌ 流程异常: {e}[/red]")
        import traceback
        console.print(f"[dim]{traceback.format_exc()[-500:]}[/dim]")
        raise typer.Exit(code=1)


@app.command()
def status():
    """查看历史产出目录。"""
    output_dir = settings.project_root / settings.OUTPUT_DIR

    console.print(f"\n[bold cyan]📂 产出目录: {output_dir}[/bold cyan]\n")

    for sub in ("dossiers", "screening", "deep_dive", "debates", "decisions"):
        sub_dir = output_dir / sub
        if sub_dir.exists():
            files = list(sub_dir.glob("*.json"))
            console.print(f"[bold]{sub}[/bold]: {len(files)} 个文件")
            for f in sorted(files, reverse=True)[:3]:
                size = f.stat().st_size
                console.print(f"  [dim]{f.name}[/dim] ({size:,} bytes)")
        else:
            console.print(f"[bold]{sub}[/bold]: [dim]目录不存在[/dim]")


if __name__ == "__main__":
    app()