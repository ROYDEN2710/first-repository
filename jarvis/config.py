from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


@dataclass
class JarvisConfig:
    model: str = os.getenv("JARVIS_MODEL", "gpt-4o-mini")
    api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    base_url: Optional[str] = os.getenv("OPENAI_BASE_URL")
    temperature: float = float(os.getenv("JARVIS_TEMPERATURE", "0.2"))
    max_steps: int = int(os.getenv("JARVIS_MAX_STEPS", "8"))
    unsafe_shell: bool = os.getenv("JARVIS_UNSAFE_SHELL", "false").lower() in {"1", "true", "yes", "on"}
    workspace_root: str = os.getenv("JARVIS_WORKSPACE_ROOT", os.getcwd())

    @staticmethod
    def from_env() -> "JarvisConfig":
        return JarvisConfig()