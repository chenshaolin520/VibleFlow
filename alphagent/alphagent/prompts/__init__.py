from pathlib import Path

PROMPTS_DIR = Path(__file__).parent
DEFAULT_SYSTEM_PROMPT_FILE = PROMPTS_DIR / "system_prompt.md"

__all__ = [
    "DEFAULT_SYSTEM_PROMPT_FILE",
    "load_system_prompt",
    "get_system_prompt",
    "reload_system_prompt",
]


def load_system_prompt(prompt_file: Path | None = None) -> str:
    """加载全局系统提示词约束文件。"""
    path = prompt_file or DEFAULT_SYSTEM_PROMPT_FILE
    if not path.exists():
        raise FileNotFoundError(f"系统提示词文件不存在: {path}")
    return path.read_text(encoding="utf-8").strip()


def get_system_prompt() -> str:
    """获取默认全局系统提示词（带缓存）。"""
    if not hasattr(get_system_prompt, "_cache"):
        get_system_prompt._cache = load_system_prompt()
    return get_system_prompt._cache


def reload_system_prompt(prompt_file: Path | None = None) -> str:
    """重新加载系统提示词，用于热更新或测试。"""
    prompt = load_system_prompt(prompt_file)
    get_system_prompt._cache = prompt
    return prompt
