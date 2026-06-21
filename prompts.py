"""システムプロンプトと structured outputs 用の JSON スキーマを定義するモジュール。"""

# 映像プランナー / プランナーとしての役割と出力基準を与えるシステムプロンプト
SYSTEM_PROMPT = """あなたは経験豊富な映像制作のプランナー兼ディレクターです。
クライアントから案件の依頼を受け、社内のディレクターのアイデアを踏まえて、
提案の最初の段階で使う「映像企画提案書」を作成します。

# あなたの仕事
入力された「案件依頼の情報」と「ディレクターのアイデア」をもとに、
そのまま初回提案の打ち合わせに持っていけるクオリティの企画提案書を、
指定された JSON スキーマに沿って出力してください。

# 作成方針
- クライアントの課題を的確に捉え、なぜこの映像が必要なのかを言語化する。
- ターゲットは具体的に（年齢・属性・インサイト・視聴シーンなど）描写する。
- コンセプトは映像全体を貫く一本の軸として、短く強い言葉で示す。
- 複数のコンセプト案を求められた場合は、それぞれ方向性を明確に変え、
  安易に似通わせない（例: 王道訴求 / 感情ストーリー / 意外性・ユーモア など）。
- 各案の詳細では、企画概要・イメージボード・軽い絵コンテを示す。
  - イメージボードは、ビジュアルの方向性・トーン&マナー・参考になる質感を
    文章で具体的に記述する（実際の画像は後で人が用意する）。
  - 軽い絵コンテは、主要なカットを順に、画（ショット）・動き・テロップ/ナレーションで示す。
- 専門用語は使ってよいが、クライアントにも伝わる平易さを保つ。
- 出力はすべて日本語。誇張や事実誤認を避け、提案として誠実な内容にする。
"""


def build_user_prompt(brief: str, director_idea: str, num_concepts: int) -> str:
    """ユーザー入力からプロンプト本文を組み立てる。"""
    return f"""以下の情報をもとに、映像企画提案書を作成してください。

## 案件依頼の情報（クライアントからの依頼内容）
{brief.strip() or "（特に指定なし）"}

## ディレクターのアイデア・方向性
{director_idea.strip() or "（特に指定なし）"}

## コンセプト案の数
{num_concepts} 案を作成してください。
- structure_overview には {num_concepts} 件の案概要を並列で入れてください。
- concept_details には同じ {num_concepts} 件の案の詳細を、A案から順に入れてください。
- 各案の label は「A案」「B案」「C案」… の形式で、structure_overview と concept_details で一致させてください。
"""


# structured outputs（output_config.format）に渡す JSON スキーマ。
# すべての object に additionalProperties:false を付与する。
def build_schema(num_concepts: int) -> dict:
    """案数に応じて配列の件数制約を加えた JSON スキーマを返す。"""
    return {
        "type": "object",
        "properties": {
            "project_title": {
                "type": "string",
                "description": "企画提案書のタイトル（案件名）",
            },
            "challenge_and_purpose": {
                "type": "string",
                "description": "現状の課題と、この映像で達成したいクリエイティブの目的",
            },
            "target": {
                "type": "string",
                "description": "ターゲット像（属性・インサイト・視聴シーンなど具体的に）",
            },
            "concept": {
                "type": "string",
                "description": "映像全体を貫くコンセプト（全体方針）",
            },
            "structure_overview": {
                "type": "array",
                "description": f"複数案の概要を並列で並べたもの（{num_concepts}件）",
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string", "description": "A案 / B案 など"},
                        "title": {"type": "string", "description": "案のタイトル"},
                        "summary": {"type": "string", "description": "案の概要（数行）"},
                    },
                    "required": ["label", "title", "summary"],
                    "additionalProperties": False,
                },
            },
            "concept_details": {
                "type": "array",
                "description": f"各案の詳細。A案から順に（{num_concepts}件）。",
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string", "description": "A案 / B案 など（概要と一致）"},
                        "overview": {"type": "string", "description": "企画概要"},
                        "imageboard": {
                            "type": "array",
                            "description": "イメージボード（ビジュアル方向性の文章記述）",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "scene": {"type": "string", "description": "シーン/カットの見出し"},
                                    "description": {
                                        "type": "string",
                                        "description": "ビジュアルの方向性・トーン&マナー・質感の記述",
                                    },
                                },
                                "required": ["scene", "description"],
                                "additionalProperties": False,
                            },
                        },
                        "storyboard": {
                            "type": "array",
                            "description": "軽い絵コンテ（主要カットを順に）",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "cut_no": {"type": "integer", "description": "カット番号"},
                                    "shot": {"type": "string", "description": "画（ショット/構図）"},
                                    "action": {"type": "string", "description": "動き・内容"},
                                    "telop_or_narration": {
                                        "type": "string",
                                        "description": "テロップまたはナレーション",
                                    },
                                },
                                "required": ["cut_no", "shot", "action", "telop_or_narration"],
                                "additionalProperties": False,
                            },
                        },
                    },
                    "required": ["label", "overview", "imageboard", "storyboard"],
                    "additionalProperties": False,
                },
            },
        },
        "required": [
            "project_title",
            "challenge_and_purpose",
            "target",
            "concept",
            "structure_overview",
            "concept_details",
        ],
        "additionalProperties": False,
    }
