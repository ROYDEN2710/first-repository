from __future__ import annotations

import json
import sys
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from .agent import create_jarvis
from .config import JarvisConfig
from .tools import TOOL_SCHEMA


app = typer.Typer(help="JARVIS — a minimal AI agent with tools")
console = Console()


@app.command()
def tools() -> None:
    """List available tools."""
    for name, spec in TOOL_SCHEMA.items():
        console.print(Panel.fit(json.dumps({"name": name, **spec}, indent=2)))


@app.command()
def ask(question: str, unsafe: bool = typer.Option(False, help="Allow unsafe shell commands")) -> None:
    cfg = JarvisConfig.from_env()
    cfg.unsafe_shell = unsafe or cfg.unsafe_shell
    agent = create_jarvis(cfg)
    answer = agent.ask(question)
    console.print(Panel(answer, title="JARVIS"))


@app.command()
def chat(unsafe: bool = typer.Option(False, help="Allow unsafe shell commands")) -> None:
    cfg = JarvisConfig.from_env()
    cfg.unsafe_shell = unsafe or cfg.unsafe_shell
    agent = create_jarvis(cfg)
    console.print(Panel("Hello, I'm JARVIS. Ask me anything. Type 'exit' to quit.", title="JARVIS"))
    try:
        while True:
            console.print("[bold cyan]> ", end="")
            line = sys.stdin.readline()
            if not line:
                break
            line = line.strip()
            if line.lower() in {"exit", "quit", ":q", "/exit"}:
                break
            if not line:
                continue
            answer = agent.ask(line)
            console.print(Panel(answer, title="JARVIS"))
    except KeyboardInterrupt:
        pass


@app.command()
def scaffold(
    name: str = typer.Argument(..., help="Project name"),
    kind: str = typer.Option("python", help="Project kind: python or node"),
    path: str = typer.Option(".", help="Destination directory"),
    description: str = typer.Option("", help="Project description"),
    license_name: str = typer.Option("MIT", help="License name"),
    init_git: bool = typer.Option(True, help="Initialize git repo"),
):
    cfg = JarvisConfig.from_env()
    agent = create_jarvis(cfg)
    r = agent.tools.scaffold_project(
        name=name, kind=kind, path=path, description=description, license_name=license_name, init_git=init_git
    )
    console.print(Panel(f"{r.output}", title="scaffold_project", subtitle="ok" if r.ok else "error"))