from __future__ import annotations

import re
from typing import Dict, List


_SENT_SEP = re.compile(r"(?<=[。！？!?])")


def simple_summary(text: str, target_chars: int) -> str:
    text = (text or "").strip()
    if not text:
        return "（模拟摘要）当前未配置真实大模型，摘要为示例占位内容。"

    parts = [p.strip() for p in _SENT_SEP.split(text) if p.strip()]
    buf = ""
    for p in parts:
        if len(buf) + len(p) <= target_chars:
            buf += p
        else:
            break
    buf = buf.strip()
    if not buf:
        buf = text[:target_chars].strip()
    if len(buf) > target_chars:
        buf = buf[:target_chars].rstrip("，。；;") + "。"
    return "（模拟摘要）" + buf


def simulated_quiz(scope_label: str) -> Dict[str, List[Dict[str, object]]]:
    return {
        "choiceQuestions": [
            {
                "question": f"关于{scope_label}，下列哪项更符合书中反复强调的观点？",
                "options": ["依赖情绪决定行动", "系统比意志力更可靠", "越忙越有效率", "拖延等于懒惰"],
                "answer": "B",
                "explanation": "书中强调用目标-路径-反馈-奖励构建系统，而非靠意志力硬扛。",
            },
            {
                "question": "书中认为拖延的常见本质是什么？",
                "options": ["缺乏天赋", "时间太少", "情绪回避", "信息不足"],
                "answer": "C",
                "explanation": "面对不确定与评价压力，人会倾向于回避困难任务。",
            },
            {
                "question": "为了让行动更容易发生，书中更推荐的做法是？",
                "options": ["一次性做完大任务", "把任务拆到 5 分钟可启动", "等有状态再开始", "只做紧急的事"],
                "answer": "B",
                "explanation": "降低启动成本，比“逼自己更快”更有效。",
            },
        ],
        "openQuestions": [
            {
                "question": "请用你的话解释：为什么“记录与复盘”能改善时间判断？",
                "answerPoints": ["用事实校准估计", "拆分降低不确定性", "复盘改善下一次策略"],
            },
            {
                "question": "结合书中方法，写出你的一条可持续行动系统（目标-路径-反馈-奖励）。",
                "answerPoints": ["目标可衡量", "路径可执行", "反馈及时", "奖励适度"],
            },
        ],
    }
