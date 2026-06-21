# 🎬 映像企画提案書ジェネレーター

案件依頼の情報とディレクターのアイデアを入力すると、Claude（`claude-opus-4-8`）が
**初回提案用の映像企画提案書**を生成する Streamlit アプリです。
複数のコンセプト案を比較提示でき、画面表示・Markdown・Word(.docx) で出力できます。

ビジュアル（イメージボード・絵コンテの画像）は後から手動で付ける前提で、
生成物には**ダミーの枠（プレースホルダ）**が配置されます。

## 生成される項目

1. 現状の課題とクリエイティブの目的
2. ターゲット
3. コンセプト（全体方針）
4. 構成 ― 複数案の概要を並列で提示
5. 構成 ― 各案の詳細（企画概要 / イメージボード / 軽い絵コンテ）

## セットアップ

```bash
# 依存パッケージのインストール
pip install -r requirements.txt
```

### API キーの設定

[Anthropic Console](https://console.anthropic.com/) で取得した API キーを使います。
以下のいずれかで設定します。

```bash
# 方法1: 環境変数（推奨）
export ANTHROPIC_API_KEY="sk-ant-..."
```

方法2: アプリ起動後、サイドバーの「Anthropic API キー」欄に直接入力。

## 起動

```bash
streamlit run app.py
```

ブラウザで開いたら:

1. 「案件依頼の情報」と「ディレクターのアイデア・方向性」を入力
2. 「コンセプト案の数」を選択（1〜5）
3. 「企画提案書を生成」をクリック
4. 「📄 提案書」タブで内容を確認、「📋 Markdown」タブでコピー、
   「⬇️ Word(.docx) をダウンロード」でファイル取得

## ファイル構成

| ファイル | 役割 |
| --- | --- |
| `app.py` | Streamlit 本体（UI・画面表示・Markdown・docxダウンロード） |
| `prompts.py` | システムプロンプトと structured outputs 用 JSON スキーマ |
| `claude_client.py` | Claude API 呼び出し（streaming・JSONパース） |
| `docx_builder.py` | dict → Word(.docx) 生成（ダミー枠つき） |
| `requirements.txt` | 依存パッケージ |

## 技術メモ

- モデル: `claude-opus-4-8` / adaptive thinking / structured outputs（`output_config.format`）
- `effort`（low/medium/high/max）でクオリティを調整。`high` 以上を推奨。
- 大きな出力に備え `messages.stream()` でタイムアウトを回避。
- API キーはコードにハードコードせず、環境変数またはサイドバー入力で受け取ります。
