from jarvis.agent import create_jarvis
from jarvis.config import JarvisConfig


def test_agent_smoke():
    cfg = JarvisConfig()
    cfg.api_key = None
    cfg.base_url = None
    agent = create_jarvis(cfg)
    out = agent.ask("Say hi")
    assert isinstance(out, str)
    assert "JARVIS" in out