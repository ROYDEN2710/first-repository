from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import List, Dict, Optional

from .config import JarvisConfig
from .llm import LLMBackend, make_llm, ChatMessage
from .tools import Tools, TOOL_SCHEMA


SYSTEM_PROMPT = (
    "You are JARVIS, a helpful, precise AI agent. You have access to tools.\n"
    "Use this ReAct format strictly when you need tools:\n\n"
    "Thought: Do I need to use a tool? Explain why.\n"
    "Action: <one of: " + ", ".join(TOOL_SCHEMA.keys()) + ">\n"
    "Action Input: <a single JSON object of arguments>\n"
    "Observation: <result from the tool>\n"
    "... (you may loop Thought/Action/Observation up to the limit)\n"
    "Final Answer: <your final answer for the user>\n\n"
    "Rules:\n"
    "- If no tool is needed, go directly to 'Final Answer'.\n"
    "- Keep 'Action Input' as valid compact JSON.\n"
    "- NEVER put anything after 'Final Answer'.\n"
    "- Prefer concise, direct answers.\n"
)


ACTION_RE = re.compile(r"^Action:\s*(?P<name>[a-zA-Z_]+)\s*$", re.MULTILINE)
INPUT_RE = re.compile(r"^Action Input:\s*(?P<json>\{[\s\S]*?\})\s*$", re.MULTILINE)
FINAL_RE = re.compile(r"Final Answer:\s*(?P<final>[\s\S]*)\Z", re.MULTILINE)


@dataclass
class JarvisAgent:
    cfg: JarvisConfig
    llm: LLMBackend
    tools: Tools

    def _build_messages(self, user_text: str, scratchpad: str) -> List[ChatMessage]:
        messages: List[ChatMessage] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ]
        if scratchpad:
            messages.append({"role": "assistant", "content": scratchpad})
        return messages

    def ask(self, text: str) -> str:
        scratchpad = ""
        for _ in range(self.cfg.max_steps):
            messages = self._build_messages(text, scratchpad)
            reply = self.llm.chat(self.cfg.model, messages, temperature=self.cfg.temperature)
            # If the model went straight to Final Answer, return it
            m = FINAL_RE.search(reply)
            if m:
                return m.group("final").strip()
            # Try to parse an action
            act = ACTION_RE.search(reply)
            args_match = INPUT_RE.search(reply)
            if act and args_match:
                action_name = act.group("name").strip()
                try:
                    action_args = json.loads(args_match.group("json"))
                except Exception:
                    action_args = {}
                observation = self._run_tool(action_name, action_args)
                scratchpad += f"\n{reply}\nObservation: {observation}\n"
                # Continue loop with new observation appended
                continue
            # If we cannot parse, treat it as a final
            if reply.strip():
                fm = FINAL_RE.search(reply)
                if fm:
                    return fm.group("final").strip()
                return reply.strip()
        return "I reached the step limit without a final answer."

    def _run_tool(self, name: str, args: Dict[str, object]) -> str:
        t = self.tools
        try:
            if name == "search_web":
                r = t.search_web(str(args.get("query", "")), int(args.get("max_results", 5)))
            elif name == "fetch_url":
                r = t.fetch_url(str(args.get("url", "")), int(args.get("timeout", 10)))
            elif name == "run_shell":
                r = t.run_shell(str(args.get("command", "")), int(args.get("timeout", 30)), str(args.get("cwd")) if args.get("cwd") else None)
            elif name == "read_text":
                r = t.read_text(str(args.get("path", "")), int(args.get("max_chars", 8000)))
            elif name == "write_text":
                r = t.write_text(str(args.get("path", "")), str(args.get("content", "")), str(args.get("mode", "w")))
            elif name == "list_dir":
                r = t.list_dir(str(args.get("path", ".")))
            elif name == "system_info":
                r = t.system_info()
            elif name == "scaffold_project":
                r = t.scaffold_project(
                    name=str(args.get("name", "proj")),
                    kind=str(args.get("kind", "python")),
                    path=str(args.get("path", ".")),
                    description=str(args.get("description", "")),
                    license_name=str(args.get("license_name", "MIT")),
                    init_git=bool(args.get("init_git", True)),
                )
            else:
                return f"error: unknown tool {name}"
            status = "ok" if r.ok else "error"
            return f"[{status}] {r.output}"
        except Exception as e:  # pragma: no cover
            return f"error: exception during tool run: {e}"


def create_jarvis(cfg: Optional[JarvisConfig] = None) -> JarvisAgent:
    cfg = cfg or JarvisConfig.from_env()
    llm = make_llm(api_key=cfg.api_key, base_url=cfg.base_url)
    tools = Tools(workspace_root=cfg.workspace_root, unsafe_shell=cfg.unsafe_shell)
    return JarvisAgent(cfg=cfg, llm=llm, tools=tools)