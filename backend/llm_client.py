import os
from typing import Any, Dict, List, Optional

import httpx


def _get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value


def llm_is_configured() -> bool:
    return bool(_get_env("DEEPSEEK_API_KEY"))


async def call_llm(messages: List[Dict[str, Any]], temperature: float = 0.7) -> str:
    api_key = _get_env("DEEPSEEK_API_KEY")
    if not api_key:
        last_user = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                last_user = str(m.get("content", "")).strip()
                break
        if last_user:
            return "【模拟回答】当前未配置 DEEPSEEK_API_KEY，后端未调用真实大模型，仅用于演示界面效果。\n\n你刚才的问题/输入是：\n" + last_user[:500]
        return "【模拟回答】当前未配置 DEEPSEEK_API_KEY，后端未调用真实大模型，仅用于演示界面效果。"

    api_base = _get_env("DEEPSEEK_API_BASE", "https://api.deepseek.com")
    model = _get_env("DEEPSEEK_MODEL", "deepseek-r1")

    url = api_base.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"}
    payload = {"model": model, "messages": messages, "temperature": temperature}

    timeout = httpx.Timeout(connect=10.0, read=60.0, write=30.0, pool=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return str(message.get("content") or "")
