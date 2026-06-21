"""映像企画提案書ジェネレーター（Streamlit 本体）。

案件依頼の情報とディレクターのアイデアを入力すると、Claude が
初回提案用の企画提案書を生成し、画面表示・Markdown・Word(.docx) で出力する。
"""

import os

import streamlit as st

from claude_client import RefusalError, generate_proposal
from docx_builder import build_docx

st.set_page_config(page_title="映像企画提案書ジェネレーター", layout="wide")


def apply_styles() -> None:
    """参考デザイン（グラスモーフィズム／オレンジ基調）を CSS で適用する。"""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;500;700;800&display=swap');

        /* 雰囲気に合う丸ゴシック系フォント */
        html, body, [data-testid="stAppViewContainer"], [class*="css"] {
            font-family: 'M PLUS Rounded 1c', sans-serif;
        }

        /* 全体のグラデーション背景（オレンジ一色系） */
        [data-testid="stAppViewContainer"] {
            background: linear-gradient(135deg, #FFEAD3 0%, #FFD9B0 50%, #FFC78C 100%);
            background-attachment: fixed;
        }
        [data-testid="stHeader"] { background: transparent; }

        /* メインコンテンツ全体を大きな半透明カードで囲む */
        [data-testid="stMainBlockContainer"] {
            max-width: 1180px;
            margin: 1.5rem auto;
            padding: 2.5rem 2.75rem;
            background: rgba(255, 255, 255, 0.45);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.7);
            border-radius: 28px;
            box-shadow: 0 16px 48px rgba(190, 110, 50, 0.16);
        }

        /* サイドバー：半透明のパネル */
        [data-testid="stSidebar"] {
            background: rgba(255, 255, 255, 0.55);
            backdrop-filter: blur(12px);
            border-right: 1px solid rgba(255, 255, 255, 0.6);
        }

        /* 見出し */
        h1, h2, h3 { color: #3B302A; letter-spacing: 0.01em; }
        h1 { font-weight: 800; }
        h2, h3 { font-weight: 700; }

        /* 各要素のカード（枠付きコンテナ）：クリーンな白カード */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255, 255, 255, 0.72);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.85) !important;
            border-radius: 20px !important;
            box-shadow: 0 8px 24px rgba(190, 120, 60, 0.12);
            margin-bottom: 1.1rem;
        }
        /* カード内側の余白 */
        [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] {
            padding: 0.4rem 0.6rem;
        }
        /* カード内の先頭見出しの上マージンを詰める */
        [data-testid="stVerticalBlockBorderWrapper"] h2:first-child,
        [data-testid="stVerticalBlockBorderWrapper"] h3:first-child {
            margin-top: 0.2rem;
        }

        /* ボタン：丸みのあるオレンジのピル */
        .stButton > button,
        .stDownloadButton > button {
            border-radius: 999px;
            border: none;
            background: #EA7A33;
            color: #ffffff;
            font-weight: 600;
            padding: 0.5rem 1.4rem;
            box-shadow: 0 6px 16px rgba(234, 122, 51, 0.30);
            transition: all 0.15s ease;
        }
        .stButton > button:hover,
        .stDownloadButton > button:hover {
            background: #D9661E;
            box-shadow: 0 8px 20px rgba(217, 102, 30, 0.38);
            transform: translateY(-1px);
            color: #ffffff;
        }

        /* 入力欄：角丸・半透明 */
        [data-testid="stTextArea"] textarea,
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input {
            border-radius: 14px;
            background: rgba(255, 255, 255, 0.7);
        }

        /* タブ：丸みのあるバー、アクティブはオレンジの下線 */
        [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: 0.5rem;
        }
        [data-testid="stTabs"] [data-baseweb="tab"] {
            border-radius: 12px 12px 0 0;
            padding: 0.4rem 1rem;
        }
        [data-testid="stTabs"] [aria-selected="true"] {
            color: #EA7A33;
        }

        /* テーブル：角丸・カード調 */
        [data-testid="stTable"] table {
            border-radius: 16px;
            overflow: hidden;
            background: rgba(255, 255, 255, 0.6);
        }

        /* 区切り線を淡く */
        hr { border-color: rgba(190, 120, 60, 0.20); }
        </style>
        """,
        unsafe_allow_html=True,
    )


apply_styles()


def build_markdown(data: dict) -> str:
    """企画提案書 dict から Markdown 全文を組み立てる（コピー用）。"""
    lines: list[str] = []
    lines.append(f"# {data.get('project_title', '映像企画提案書')}")
    lines.append("")
    lines.append("## 1. 現状の課題とクリエイティブの目的")
    lines.append(data.get("challenge_and_purpose", ""))
    lines.append("")
    lines.append("## 2. ターゲット")
    lines.append(data.get("target", ""))
    lines.append("")
    lines.append("## 3. コンセプト")
    lines.append(data.get("concept", ""))
    lines.append("")

    lines.append("## 4. 構成（複数案の概要）")
    lines.append("")
    lines.append("| 案 | タイトル | 概要 |")
    lines.append("| --- | --- | --- |")
    for item in data.get("structure_overview", []):
        summary = item.get("summary", "").replace("\n", " ")
        lines.append(f"| {item.get('label', '')} | {item.get('title', '')} | {summary} |")
    lines.append("")

    lines.append("## 5. 構成（各案の詳細）")
    lines.append("")
    for detail in data.get("concept_details", []):
        label = detail.get("label", "")
        lines.append(f"### {label}")
        lines.append("")
        lines.append("**企画概要**")
        lines.append("")
        lines.append(detail.get("overview", ""))
        lines.append("")
        lines.append("**イメージボード**")
        lines.append("")
        for ib in detail.get("imageboard", []):
            scene = ib.get("scene", "")
            lines.append(f"- **{scene}**: {ib.get('description', '')}")
            lines.append(f"  - ［ビジュアル挿入欄：{label} / {scene}］")
        lines.append("")
        lines.append("**軽い絵コンテ**")
        lines.append("")
        lines.append("| No. | 画 | ショット | 動き・内容 | テロップ/ナレーション |")
        lines.append("| --- | --- | --- | --- | --- |")
        for cut in detail.get("storyboard", []):
            action = cut.get("action", "").replace("\n", " ")
            tn = cut.get("telop_or_narration", "").replace("\n", " ")
            lines.append(
                f"| {cut.get('cut_no', '')} | ［画］ | {cut.get('shot', '')} | {action} | {tn} |"
            )
        lines.append("")

    return "\n".join(lines)


def render_proposal(data: dict) -> None:
    """画面上に企画提案書を整形表示する（ダミー枠つき）。"""
    st.title(data.get("project_title", "映像企画提案書"))

    with st.container(border=True):
        st.header("1. 現状の課題とクリエイティブの目的")
        st.write(data.get("challenge_and_purpose", ""))

    with st.container(border=True):
        st.header("2. ターゲット")
        st.write(data.get("target", ""))

    with st.container(border=True):
        st.header("3. コンセプト")
        st.write(data.get("concept", ""))

    with st.container(border=True):
        st.header("4. 構成（複数案の概要）")
        overview = data.get("structure_overview", [])
        if overview:
            st.table(
                [
                    {
                        "案": o.get("label", ""),
                        "タイトル": o.get("title", ""),
                        "概要": o.get("summary", ""),
                    }
                    for o in overview
                ]
            )

    with st.container(border=True):
        st.header("5. 構成（各案の詳細）")
        details = data.get("concept_details", [])
        if details:
            tabs = st.tabs([d.get("label", f"案{i+1}") for i, d in enumerate(details)])
            for tab, detail in zip(tabs, details):
                with tab:
                    label = detail.get("label", "")
                    st.subheader("企画概要")
                    st.write(detail.get("overview", ""))

                    st.subheader("イメージボード")
                    for ib in detail.get("imageboard", []):
                        scene = ib.get("scene", "")
                        st.markdown(f"**{scene}**")
                        st.write(ib.get("description", ""))
                        with st.container(border=True):
                            st.caption(f"［ビジュアル挿入欄：{label} / {scene}］")
                            st.markdown("&nbsp;\n\n&nbsp;", unsafe_allow_html=True)

                    st.subheader("軽い絵コンテ")
                    storyboard = detail.get("storyboard", [])
                    if storyboard:
                        st.table(
                            [
                                {
                                    "No.": c.get("cut_no", ""),
                                    "画": "［画］",
                                    "ショット": c.get("shot", ""),
                                    "動き・内容": c.get("action", ""),
                                    "テロップ/ナレーション": c.get("telop_or_narration", ""),
                                }
                                for c in storyboard
                            ]
                        )


# ---- サイドバー（設定）----
with st.sidebar:
    st.header("設定")
    env_key = os.environ.get("ANTHROPIC_API_KEY", "")
    api_key_input = st.text_input(
        "Anthropic API キー",
        type="password",
        help="未入力の場合は環境変数 ANTHROPIC_API_KEY を使用します。",
    ).strip()
    api_key = api_key_input or env_key or None
    if api_key_input:
        st.caption("サイドバーに入力されたキーを使用します。")
    elif env_key:
        st.caption("環境変数のキーを使用します。")

    effort = st.select_slider(
        "生成のクオリティ（effort）",
        options=["low", "medium", "high", "max"],
        value="high",
        help="high 以上を推奨。max は最も丁寧ですが時間がかかります。",
    )

# ---- メイン（入力フォーム）----
st.title("映像企画提案書ジェネレーター")
st.caption("案件依頼の情報とディレクターのアイデアから、初回提案用の企画提案書を生成します。")

with st.container(border=True):
    col1, col2 = st.columns(2)
    with col1:
        brief = st.text_area(
            "案件依頼の情報",
            height=240,
            placeholder="クライアント名・業種・商材／目的・ゴール／ターゲット／尺・媒体／納期・予算感 など、わかる範囲で。",
        )
    with col2:
        director_idea = st.text_area(
            "ディレクターのアイデア・方向性",
            height=240,
            placeholder="表現の方向性、参考イメージ、トーン、やりたいこと・避けたいこと など。",
        )

    num_concepts = st.number_input(
        "コンセプト案の数", min_value=1, max_value=5, value=2, step=1
    )
    generate_clicked = st.button("企画提案書を生成", type="primary")

if generate_clicked:
    if not api_key:
        st.error("API キーが設定されていません。サイドバーで入力するか、環境変数を設定してください。")
    elif not api_key.isascii():
        st.error(
            "API キーに使用できない文字（全角・日本語など）が含まれています。"
            "サイドバーの入力欄を確認し、半角の正しいキーを入力するか、空にして環境変数のキーを使用してください。"
        )
    elif not brief.strip() and not director_idea.strip():
        st.error("案件依頼の情報、またはディレクターのアイデアのどちらかは入力してください。")
    else:
        try:
            with st.spinner(f"Claude が {num_concepts} 案を生成中…（数分かかる場合があります）"):
                data = generate_proposal(
                    brief=brief,
                    director_idea=director_idea,
                    num_concepts=int(num_concepts),
                    api_key=api_key,
                    effort=effort,
                )
            st.session_state["proposal"] = data
        except RefusalError as e:
            st.error(str(e))
        except Exception as e:  # noqa: BLE001 - UI 上でエラー内容を提示するため
            st.error(f"生成中にエラーが発生しました: {e}")

# ---- 結果表示 ----
if "proposal" in st.session_state:
    data = st.session_state["proposal"]

    st.divider()
    tab_view, tab_md = st.tabs(["提案書", "Markdown（コピー用）"])

    with tab_view:
        render_proposal(data)

    with tab_md:
        md = build_markdown(data)
        st.code(md, language="markdown")

    # ダウンロード
    title = data.get("project_title", "映像企画提案書")
    docx_buffer = build_docx(data)
    st.download_button(
        "Word(.docx) をダウンロード",
        data=docx_buffer,
        file_name=f"{title}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
