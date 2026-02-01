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
            return (
                "⚠️ 【演示模式：未检测到有效 API Key】\n\n"
                "当前处于模拟回答模式。如果你已配置 Key，请检查 .env 文件是否加载成功或 API Base 是否正确。\n\n"
                "你刚才的问题是：" + last_user[:200] + "...\n\n"
                "（模拟回答）：这本书强调了心智成长的重要性，建议通过积累和耐心来对抗焦虑。真正的知识不是通过速成获得的，而是通过长期的实践和思考沉淀下来的。"
            )
        return "⚠️ 【演示模式】未配置 DEEPSEEK_API_KEY，当前仅展示 UI 交互。"

    api_base = _get_env("DEEPSEEK_API_BASE", "https://api.deepseek.com")
    model = _get_env("DEEPSEEK_MODEL", "deepseek-r1")
    
    # 自动映射模型名：DeepSeek 官方 API 的 R1 模型标识符通常是 deepseek-reasoner
    if model == "deepseek-r1" and "deepseek.com" in api_base:
        model = "deepseek-reasoner"

    # 智能构建 URL，防止重复拼接 /chat/completions
    api_base = api_base.rstrip("/")
    if api_base.endswith("/chat/completions"):
        url = api_base
    else:
        url = api_base + "/chat/completions"

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": messages, "temperature": temperature}

    timeout = httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message") or {}
        return str(message.get("content") or "")
    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        print(f"LLM Call Error: {error_msg}")
        return (
            "【调用失败，已降级为模拟回答】\n"
            f"原因：{error_msg}\n\n"
            "排查建议：\n"
            "1) 检查 DEEPSEEK_API_BASE 配置（官方应为 https://api.deepseek.com）\n"
            "2) 检查 DEEPSEEK_API_KEY 是否填错或过期\n"
            "3) 检查 DEEPSEEK_MODEL（官方 R1 请用 deepseek-reasoner）\n"
        )
