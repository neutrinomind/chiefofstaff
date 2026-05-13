"""Minimal FastAPI web UI backed by AsyncAnthropic.

Run with ``python web_interface.py`` (default port **8001**). Override with env
``WEB_PORT`` (e.g. ``WEB_PORT=8000``). Requires ``ANTHROPIC_API_KEY`` in the
environment or ``.env`` (see ``.env.example``).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List

from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

load_dotenv()


@dataclass
class ChatConfig:
    MODEL: str = "claude-opus-4-1-20250805"


CONFIG = ChatConfig()


class ConversationManager:
    """In-memory conversation for the web API."""

    def __init__(self) -> None:
        self.messages: List[Dict[str, str]] = []

    def add_pair(self, user: str, assistant: str) -> None:
        self.messages.append({"role": "user", "content": user})
        self.messages.append({"role": "assistant", "content": assistant})


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


app = FastAPI(title="Financial Ops Chat")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_manager = ConversationManager()
_client: AsyncAnthropic | None = None


def get_client() -> AsyncAnthropic:
    global _client
    if _client is None:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY is not set")
        _client = AsyncAnthropic(api_key=key)
    return _client


INDEX_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Ops Chat</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 2rem auto; padding: 0 1rem; }
    #log { border: 1px solid #ccc; border-radius: 8px; padding: 1rem; min-height: 200px; white-space: pre-wrap; background: #fafafa; }
    #row { display: flex; gap: 0.5rem; margin-top: 1rem; }
    input[type=text] { flex: 1; padding: 0.5rem; }
    button { padding: 0.5rem 1rem; }
  </style>
</head>
<body>
  <h1>💬 Ops Chat</h1>
  <div id="log"></div>
  <div id="row">
    <input id="msg" type="text" placeholder="Type a message…" />
    <button id="send">Send</button>
  </div>
  <script>
    const log = document.getElementById('log');
    const msg = document.getElementById('msg');
    const send = document.getElementById('send');

    async function refresh() {
      const r = await fetch('/api/history');
      const data = await r.json();
      log.textContent = data.items.map(x => x.role + ': ' + x.content).join('\\n\\n');
    }

    async function postChat() {
      const text = msg.value.trim();
      if (!text) return;
      msg.value = '';
      const r = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text })
      });
      if (!r.ok) {
        log.textContent = 'Error: ' + await r.text();
        return;
      }
      const data = await r.json();
      log.textContent += (log.textContent ? '\\n\\n' : '') + 'user: ' + text + '\\n\\nassistant: ' + data.reply;
    }

    send.onclick = postChat;
    msg.addEventListener('keydown', e => { if (e.key === 'Enter') postChat(); });
    refresh();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return INDEX_HTML


@app.get("/api/history")
async def history() -> Dict[str, Any]:
    items: List[Dict[str, Any]] = []
    for i, m in enumerate(_manager.messages):
        items.append({"idx": i, "role": m["role"], "content": m["content"]})
    return {"items": items, "exported_at": datetime.now(timezone.utc).isoformat()}


@app.post("/api/chat")
async def chat(body: ChatRequest) -> Dict[str, str]:
    client = get_client()
    prior = list(_manager.messages)
    api_messages = prior + [{"role": "user", "content": body.message}]
    reply_parts: List[str] = []
    async with client.messages.stream(
        model=CONFIG.MODEL,
        max_tokens=4096,
        messages=api_messages,
    ) as stream:
        async for text in stream.text_stream:
            reply_parts.append(text)
    reply = "".join(reply_parts)
    _manager.add_pair(body.message, reply)
    return {"reply": reply}


def main() -> None:
    import uvicorn

    port = int(os.getenv("WEB_PORT", "8001"))
    print(f"Serving Ops Chat at http://127.0.0.1:{port}/ (set WEB_PORT to override)\n")
    uvicorn.run("web_interface:app", host="0.0.0.0", port=port, reload=False)


if __name__ == "__main__":
    main()
