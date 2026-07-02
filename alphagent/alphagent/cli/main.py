from __future__ import annotations

import argparse
import sys
import uuid

from dotenv import load_dotenv

from alphagent.cli.client import AlphaAgentClient
from alphagent.cli.repl import run_repl


def main(argv: list[str] | None = None) -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(
        prog="alphagent",
        description="AlphaAgent CLI - 业务流程共创对话客户端",
    )
    parser.add_argument(
        "--api-url",
        default=None,
        help="API 地址 (默认 ALPHAGENT_API_URL 或 http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="模型，格式 provider/model，如 deepseek/deepseek-v4-pro",
    )
    parser.add_argument(
        "--conversation-id",
        default=None,
        help="对话 ID (默认自动生成)",
    )

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("chat", help="启动交互式对话 (默认)")

    status_parser = subparsers.add_parser("status", help="检查服务端状态")
    status_parser.set_defaults(command="status")

    validate_parser = subparsers.add_parser("validate", help="验证指定对话的流程数据")
    validate_parser.add_argument("conversation_id", help="对话 ID")

    send_parser = subparsers.add_parser("send", help="发送单条消息")
    send_parser.add_argument("message", help="用户消息")
    send_parser.add_argument(
        "--conversation-id",
        dest="send_conversation_id",
        default=None,
        help="对话 ID",
    )

    args = parser.parse_args(argv)
    command = args.command or "chat"
    client = AlphaAgentClient(base_url=args.api_url)

    if command == "chat":
        return run_repl(
            client,
            conversation_id=args.conversation_id,
            model=args.model,
        )

    if command == "status":
        try:
            health = client.health()
            print(f"服务: {client.base_url}")
            print(f"状态: 正常")
            print(f"默认模型: {health.get('default_model')}")
            return 0
        except Exception as exc:
            print(f"服务不可用 ({client.base_url}): {exc}", file=sys.stderr)
            return 1

    if command == "validate":
        try:
            result = client.validate(args.conversation_id)
            print(f"对话: {args.conversation_id}")
            print(f"验证: {'通过' if result.get('valid') else '未通过'}")
            print(f"错误数: {result.get('error_count', 0)}")
            for error in result.get("errors", []):
                print(f"  - {error.get('field')}: {error.get('message')}")
            return 0 if result.get("valid") else 1
        except Exception as exc:
            print(f"验证失败: {exc}", file=sys.stderr)
            return 1

    if command == "send":
        conversation_id = args.send_conversation_id or args.conversation_id or f"cli-{uuid.uuid4().hex[:8]}"
        try:
            result = client.chat(conversation_id, args.message, model=args.model)
            print(result.get("agent_message", ""))
            return 0
        except Exception as exc:
            print(f"发送失败: {exc}", file=sys.stderr)
            return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
