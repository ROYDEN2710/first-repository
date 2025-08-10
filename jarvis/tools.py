from __future__ import annotations

import json
import os
import platform
import shlex
import shutil
import subprocess
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

try:
    from duckduckgo_search import DDGS  # type: ignore
except Exception:  # pragma: no cover
    DDGS = None  # type: ignore


@dataclass
class ToolResult:
    name: str
    output: str
    ok: bool = True


class Tools:
    def __init__(self, workspace_root: str, unsafe_shell: bool = False) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.unsafe_shell = unsafe_shell

    def _resolve_path(self, path: str) -> Path:
        p = Path(path)
        if not p.is_absolute():
            p = self.workspace_root / p
        return p.resolve()

    def search_web(self, query: str, max_results: int = 5) -> ToolResult:
        if DDGS is None:
            return ToolResult("search_web", "duckduckgo-search not available", ok=False)
        try:
            results: List[Dict[str, Any]] = []
            with DDGS() as ddgs:  # type: ignore
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title"),
                        "href": r.get("href"),
                        "body": r.get("body"),
                    })
            return ToolResult("search_web", json.dumps(results[:max_results], ensure_ascii=False))
        except Exception as e:  # pragma: no cover
            return ToolResult("search_web", f"error: {e}", ok=False)

    def fetch_url(self, url: str, timeout: int = 10) -> ToolResult:
        try:
            resp = requests.get(url, timeout=timeout)
            content_type = resp.headers.get("content-type", "")
            text = resp.text
            truncated = text[:8000]
            meta = {"status": resp.status_code, "content_type": content_type, "truncated": len(text) > len(truncated)}
            return ToolResult("fetch_url", json.dumps({"meta": meta, "text": truncated}, ensure_ascii=False))
        except Exception as e:  # pragma: no cover
            return ToolResult("fetch_url", f"error: {e}", ok=False)

    def run_shell(self, command: str, timeout: int = 30, cwd: Optional[str] = None) -> ToolResult:
        if not self.unsafe_shell:
            disallowed = {"rm", "shutdown", "reboot", "mkfs", "dd", ":(){:|:&};:", "poweroff"}
            tokens = shlex.split(command)
            if any(tok in disallowed for tok in tokens):
                return ToolResult("run_shell", "unsafe command blocked; enable --unsafe to allow", ok=False)
        try:
            resolved_cwd = self._resolve_path(cwd) if cwd else self.workspace_root
            proc = subprocess.run(
                command,
                shell=True,
                cwd=str(resolved_cwd),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            output = textwrap.dedent(
                f"""
                exit_code: {proc.returncode}
                stdout:\n{proc.stdout}\n
                stderr:\n{proc.stderr}
                """
            ).strip()
            return ToolResult("run_shell", output, ok=(proc.returncode == 0))
        except subprocess.TimeoutExpired:
            return ToolResult("run_shell", "timeout", ok=False)
        except Exception as e:  # pragma: no cover
            return ToolResult("run_shell", f"error: {e}", ok=False)

    def read_text(self, path: str, max_chars: int = 8000) -> ToolResult:
        try:
            p = self._resolve_path(path)
            text = p.read_text(encoding="utf-8", errors="replace")
            if len(text) > max_chars:
                text = text[:max_chars]
            return ToolResult("read_text", text)
        except Exception as e:
            return ToolResult("read_text", f"error: {e}", ok=False)

    def write_text(self, path: str, content: str, mode: str = "w") -> ToolResult:
        try:
            p = self._resolve_path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open(mode, encoding="utf-8") as f:
                f.write(content)
            return ToolResult("write_text", f"wrote {len(content)} chars to {p}")
        except Exception as e:
            return ToolResult("write_text", f"error: {e}", ok=False)

    def list_dir(self, path: str = ".") -> ToolResult:
        try:
            p = self._resolve_path(path)
            entries = []
            for entry in sorted(p.iterdir()):
                entries.append({
                    "name": entry.name,
                    "is_dir": entry.is_dir(),
                    "size": entry.stat().st_size if entry.is_file() else None,
                })
            return ToolResult("list_dir", json.dumps(entries, ensure_ascii=False))
        except Exception as e:
            return ToolResult("list_dir", f"error: {e}", ok=False)

    def system_info(self) -> ToolResult:
        info = {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "cwd": str(self.workspace_root),
            "which_python": shutil.which("python"),
        }
        return ToolResult("system_info", json.dumps(info, ensure_ascii=False))

    def scaffold_project(
        self,
        name: str,
        kind: str = "python",
        path: str = ".",
        description: str = "",
        license_name: str = "MIT",
        init_git: bool = True,
    ) -> ToolResult:
        try:
            root = self._resolve_path(path) / name
            if root.exists():
                return ToolResult("scaffold_project", f"error: path already exists: {root}", ok=False)
            root.mkdir(parents=True, exist_ok=False)

            if kind.lower() == "python":
                pkg = name.replace("-", "_")
                (root / pkg).mkdir()
                (root / pkg / "__init__.py").write_text("__all__ = []\n", encoding="utf-8")
                (root / pkg / "__main__.py").write_text(
                    """def main():\n    print(\"Hello from %s!\")\n\nif __name__ == '__main__':\n    main()\n""" % name,
                    encoding="utf-8",
                )
                (root / "README.md").write_text(f"# {name}\n\n{description}\n", encoding="utf-8")
                (root / "requirements.txt").write_text("", encoding="utf-8")
                (root / ".gitignore").write_text("__pycache__/\n.env\n.venv/\n*.pyc\n", encoding="utf-8")
                (root / "tests").mkdir()
                (root / "tests" / "test_smoke.py").write_text(
                    """def test_true():\n    assert True\n""",
                    encoding="utf-8",
                )
                license_text = f"{license_name} License\n\nGenerated by JARVIS\n"
                (root / "LICENSE").write_text(license_text, encoding="utf-8")

            elif kind.lower() == "node":
                (root / "src").mkdir()
                (root / "src" / "index.js").write_text("console.log('Hello from %s');\n" % name, encoding="utf-8")
                package_json = {
                    "name": name,
                    "version": "0.1.0",
                    "description": description,
                    "license": license_name,
                    "type": "module",
                    "scripts": {"start": "node src/index.js"},
                }
                (root / "package.json").write_text(json.dumps(package_json, indent=2), encoding="utf-8")
                (root / "README.md").write_text(f"# {name}\n\n{description}\n", encoding="utf-8")
                (root / ".gitignore").write_text("node_modules/\n.env\n", encoding="utf-8")
                (root / "LICENSE").write_text(f"{license_name} License\n\nGenerated by JARVIS\n", encoding="utf-8")
            else:
                return ToolResult("scaffold_project", f"error: unknown kind {kind}", ok=False)

            if init_git:
                try:
                    subprocess.run("git init", shell=True, cwd=str(root), check=False, capture_output=True, text=True)
                except Exception:
                    pass

            return ToolResult("scaffold_project", f"created project at {root}")
        except Exception as e:
            return ToolResult("scaffold_project", f"error: {e}", ok=False)


TOOL_SCHEMA = {
    "search_web": {
        "args": {"query": "str", "max_results": "int?"},
        "desc": "Search the web for up-to-date information",
    },
    "fetch_url": {
        "args": {"url": "str", "timeout": "int?"},
        "desc": "Fetch a URL and return text contents (truncated)",
    },
    "run_shell": {
        "args": {"command": "str", "timeout": "int?", "cwd": "str?"},
        "desc": "Run a shell command inside the workspace (safe by default)",
    },
    "read_text": {
        "args": {"path": "str", "max_chars": "int?"},
        "desc": "Read a text file",
    },
    "write_text": {
        "args": {"path": "str", "content": "str", "mode": "str?"},
        "desc": "Write text to a file",
    },
    "list_dir": {
        "args": {"path": "str?"},
        "desc": "List directory entries",
    },
    "system_info": {
        "args": {},
        "desc": "Get system/platform info",
    },
    "scaffold_project": {
        "args": {
            "name": "str",
            "kind": "str? (python|node)",
            "path": "str?",
            "description": "str?",
            "license_name": "str?",
            "init_git": "bool?",
        },
        "desc": "Create a new project skeleton (python or node) in the workspace",
    },
}