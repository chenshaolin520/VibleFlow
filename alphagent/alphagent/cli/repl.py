from __future__ import annotations

import sys
import uuid
from typing import Any

from alphagent.cli.client import AlphaAgentClient


HELP_TEXT = """\
命令:
  /help      显示帮助
  /new       开始新对话
  /validate  验证当前流程数据
  /status    查看服务端状态
  /quit      退出
"""


def _print_validation(result: dict[str, Any]) -> None:
    if result.get("is_valid"):
        print("  [验证通过]")
        return

    errors = result.get("validation_errors") or result.get("errors") or []
    if not errors:
        return

    print("  [验证未通过]")
    for error in errors[:5]:
        field = error.get("field", "?")
        message = error.get("message", "")
        print(f"    - {field}: {message}")
    remaining = len(errors) - 5
    if remaining > 0:
        print(f"    ... 还有 {remaining} 项")


def run_repl(
    client: AlphaAgentClient,
    *,
    conversation_id: str | None = None,
    model: str | None = None,
) -> int:
    conversation_id = conversation_id or f"cli-{uuid.uuid4().hex[:8]}"

    try:
        health = client.health()
    except Exception as exc:
        print(f"无法连接 AlphaAgent 服务 ({client.base_url}): {exc}", file=sys.stderr)
        print("请先运行: alphagent-server", file=sys.stderr)
        return 1

    default_model = health.get("default_model") or model or "未配置"
    print(f"AlphaAgent CLI | 服务: {client.base_url} | 模型: {default_model}")
    print(f"对话 ID: {conversation_id}")
    print("输入 /help 查看命令，开始描述你的业务流程。\n")

    while True:
        try:
            user_input = input("你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            return 0

        if not user_input:
            continue

        if user_input.startswith("/"):
            command = user_input.split()[0].lower()
            if command in {"/quit", "/exit", "/q"}:
                print("再见。")
                return 0
            if command == "/help":
                print(HELP_TEXT)
                continue
            if command == "/new":
                conversation_id = f"cli-{uuid.uuid4().hex[:8]}"
                print(f"已开始新对话: {conversation_id}")
                continue
            if command == "/status":
                try:
                    status = client.health()
                    print(f"  服务正常 | 默认模型: {status.get('default_model')}")
                except Exception as exc:
                    print(f"  服务不可用: {exc}", file=sys.stderr)
                continue
            if command == "/validate":
                try:
                    result = client.validate(conversation_id)
                    if result.get("valid"):
                        print("  [验证通过]")
                    else:
                        _print_validation(result)
                except Exception as exc:
                    print(f"  验证失败: {exc}", file=sys.stderr)
                continue

            print(f"未知命令: {command}，输入 /help 查看帮助")
            continue

        try:
            result = client.chat(conversation_id, user_input, model=model)
        except Exception as exc:
            print(f"请求失败: {exc}", file=sys.stderr)
            continue

        print(f"\nAgent ({result.get('model', '?')}): {result.get('agent_message', '')}\n")
        _print_validation(result)
        if result.get("validation_errors"):
            print()
