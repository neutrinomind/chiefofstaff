"""Interactive CLI chat with Anthropic Claude."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()


@dataclass
class ChatConfig:
    """Single source of truth for chat model configuration."""

    MODEL: str = "claude-opus-4-1-20250805"


CONFIG = ChatConfig()


class ConversationManager:
    """Persists and manages conversation history as JSONL."""

    def __init__(self, storage_path: Optional[Path] = None) -> None:
        self.storage_path = storage_path or Path(
            os.environ.get("CHAT_HISTORY_PATH", "agent_conversations.jsonl")
        )
        self.conversation_history: List[Dict[str, Any]] = []
        self._load_existing()

    def _load_existing(self) -> None:
        if not self.storage_path.exists():
            return
        with open(self.storage_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    self.conversation_history.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    def add_message(self, role: str, content: str) -> None:
        self.conversation_history.append(
            {
                "role": role,
                "content": content,
                "ts": datetime.now(timezone.utc).isoformat(),
            }
        )

    def save_conversation(self) -> None:
        """Rewrite JSONL with full history (no duplicate appends)."""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, "w", encoding="utf-8") as f:
            for msg in self.conversation_history:
                f.write(json.dumps(msg, ensure_ascii=False) + "\n")

    def clear(self) -> None:
        self.conversation_history.clear()
        if self.storage_path.exists():
            self.storage_path.unlink()

    def export_to(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for msg in self.conversation_history:
                f.write(json.dumps(msg, ensure_ascii=False) + "\n")


class AgentCLI:
    """Command-line interface for streaming chat with slash commands."""

    def __init__(self) -> None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            print("❌ Set ANTHROPIC_API_KEY in your environment or .env file.")
            sys.exit(1)
        self.client = Anthropic(api_key=api_key)
        self.manager = ConversationManager()
        self.config = CONFIG

    def _messages_for_api(self) -> List[Dict[str, str]]:
        out: List[Dict[str, str]] = []
        for m in self.manager.conversation_history:
            role = m.get("role")
            content = m.get("content")
            if role in ("user", "assistant") and isinstance(content, str):
                out.append({"role": role, "content": content})
        return out

    def stream_chat(self, user_text: str) -> None:
        self.manager.add_message("user", user_text)
        self.manager.save_conversation()

        messages = self._messages_for_api()
        print("\n🤖 Assistant:\n")

        chunks: List[str] = []
        with self.client.messages.stream(
            model=self.config.MODEL,
            max_tokens=4096,
            messages=messages,
        ) as stream:
            for text in stream.text_stream:
                print(text, end="", flush=True)
                chunks.append(text)
        print("\n")

        assistant_reply = "".join(chunks)
        self.manager.add_message("assistant", assistant_reply)
        self.manager.save_conversation()

    def cmd_help(self) -> None:
        print(
            """
📖 Commands:
  /help     — Show this help
  /summary  — Summarize org & finops themes from this chat
  /clear    — Clear in-memory history and delete the JSONL file
  /export   — /export <path> — Write current history to a file
  /quit     — Exit
"""
        )

    def _truncated_messages_for_summary(self, max_messages: int = 80) -> List[Dict[str, str]]:
        """Use the real conversation from memory; cap length for very long chats."""
        msgs = self._messages_for_api()
        if len(msgs) <= max_messages:
            return list(msgs)
        return msgs[-max_messages:]

    def get_summary(self) -> None:
        msgs = self._truncated_messages_for_summary()
        if not msgs:
            print("Nothing to summarize yet.")
            return
        system = (
            "You summarize working sessions for finance and operations leaders. "
            "From the conversation messages, extract what was learned or clarified about "
            "the organization, financial operations (close, AP/AR, payroll, treasury, "
            "systems, controls, metrics), stakeholders, constraints, and next steps. "
            "Use short bullets; stay factual to the chat; under ~250 words."
        )
        summary_prompt = (
            "Summarize what we have established in this thread about the org and finops "
            "so far. Call out open questions or risks if the user raised any."
        )
        api_messages = msgs + [{"role": "user", "content": summary_prompt}]
        print("\n📝 Summary:\n")
        chunks: List[str] = []
        with self.client.messages.stream(
            model=self.config.MODEL,
            max_tokens=2048,
            system=system,
            messages=api_messages,
        ) as stream:
            for text in stream.text_stream:
                print(text, end="", flush=True)
                chunks.append(text)
        print("\n")

    def cmd_clear(self) -> None:
        self.manager.clear()
        print("🧹 Conversation cleared.")

    def cmd_export(self, arg: str) -> None:
        path = Path(arg.strip()).expanduser()
        self.manager.export_to(path)
        print(f"💾 Exported to {path}")

    def run(self) -> None:
        print(f"💬 Claude CLI ({self.config.MODEL}) — type /help for commands.\n")
        while True:
            try:
                line = input("You> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nBye!")
                break
            if not line:
                continue
            if line.startswith("/"):
                parts = line.split(maxsplit=1)
                cmd = parts[0].lower()
                arg = parts[1] if len(parts) > 1 else ""
                if cmd in ("/quit", "/exit", "/q"):
                    print("Bye!")
                    break
                if cmd == "/help":
                    self.cmd_help()
                elif cmd == "/summary":
                    self.get_summary()
                elif cmd == "/clear":
                    self.cmd_clear()
                elif cmd == "/export":
                    if not arg:
                        print("Usage: /export <path>")
                    else:
                        self.cmd_export(arg)
                else:
                    print(f"Unknown command {cmd}. Try /help.")
                continue
            self.stream_chat(line)


def main() -> None:
    AgentCLI().run()


if __name__ == "__main__":
    main()
