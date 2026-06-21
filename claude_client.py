"""Claude（claude-opus-4-8）を呼び出して企画提案書データを生成するモジュール。"""

import json

import anthropic

from prompts import SYSTEM_PROMPT, build_schema, build_user_prompt

MODEL = "claude-opus-4-8"
MAX_TOKENS = 64000


class RefusalError(Exception):
    """Claude が安全上の理由で生成を拒否した場合に送出する。"""


def generate_proposal(
    brief: str,
    director_idea: str,
    num_concepts: int,
    api_key: str | None = None,
    effort: str = "high",
) -> dict:
    """企画提案書を生成し、パース済みの dict を返す。

    Args:
        brief: 案件依頼の情報。
        director_idea: ディレクターのアイデア・方向性。
        num_concepts: 生成するコンセプト案の数。
        api_key: 明示的に渡す API キー。None なら環境変数等から解決。
        effort: 推論の effort（low/medium/high/max）。

    Returns:
        スキーマに沿ったパース済み dict。

    Raises:
        RefusalError: Claude が拒否した場合。
    """
    # api_key が None の場合は環境変数 ANTHROPIC_API_KEY 等から解決される
    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    schema = build_schema(num_concepts)
    user_prompt = build_user_prompt(brief, director_idea, num_concepts)

    # 大きな出力になり得るため streaming で取得し、タイムアウトを避ける
    with client.messages.stream(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        thinking={"type": "adaptive"},
        output_config={
            "effort": effort,
            "format": {"type": "json_schema", "schema": schema},
        },
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        detail = ""
        if message.stop_details:
            detail = f"（理由: {message.stop_details.category}）"
        raise RefusalError(f"生成が安全上の理由で拒否されました{detail}")

    # structured outputs 使用時、最初の text ブロックが有効な JSON 文字列
    text = next((b.text for b in message.content if b.type == "text"), None)
    if text is None:
        raise ValueError("テキスト出力が得られませんでした。")

    return json.loads(text)
