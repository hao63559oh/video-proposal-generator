"""企画提案書の dict から Word(.docx) を生成するモジュール。

イメージボード・絵コンテのビジュアル欄には、後から手動で画像を貼るための
ダミー枠（罫線付き・グレー網掛けの空セル）をプレースホルダとして配置する。
"""

import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor

# ダミー枠の見た目
_PLACEHOLDER_SHADE = "D9D9D9"  # グレー網掛け
_PLACEHOLDER_HEIGHT_PT = 90    # 枠の高さ（おおよそ）


def _set_cell_shading(cell, hex_color: str) -> None:
    """セルに網掛け（背景色）を設定する。"""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _add_image_placeholder(doc: Document, caption: str) -> None:
    """画像を後で貼るためのダミー枠（1セルの表）を追加する。"""
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"  # 罫線
    cell = table.cell(0, 0)
    _set_cell_shading(cell, _PLACEHOLDER_SHADE)

    # 高さを確保するために空段落をいくつか入れる
    para = cell.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run(f"［ビジュアル挿入欄：{caption}］")
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

    # 高さ確保用の余白段落
    spacer = cell.add_paragraph()
    spacer.paragraph_format.space_before = Pt(_PLACEHOLDER_HEIGHT_PT / 2)

    doc.add_paragraph()  # 枠の後に余白


def _add_heading(doc: Document, text: str, level: int) -> None:
    doc.add_heading(text, level=level)


def build_docx(data: dict) -> io.BytesIO:
    """企画提案書 dict から .docx を生成し BytesIO で返す。"""
    doc = Document()

    # タイトル
    doc.add_heading(data.get("project_title", "映像企画提案書"), level=0)

    # 1. 現状の課題とクリエイティブの目的
    _add_heading(doc, "1. 現状の課題とクリエイティブの目的", 1)
    doc.add_paragraph(data.get("challenge_and_purpose", ""))

    # 2. ターゲット
    _add_heading(doc, "2. ターゲット", 1)
    doc.add_paragraph(data.get("target", ""))

    # 3. コンセプト
    _add_heading(doc, "3. コンセプト", 1)
    doc.add_paragraph(data.get("concept", ""))

    # 4. 構成 ― 複数案の概要を並列
    _add_heading(doc, "4. 構成（複数案の概要）", 1)
    overview = data.get("structure_overview", [])
    if overview:
        table = doc.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        hdr[0].text = "案"
        hdr[1].text = "タイトル"
        hdr[2].text = "概要"
        for item in overview:
            row = table.add_row().cells
            row[0].text = item.get("label", "")
            row[1].text = item.get("title", "")
            row[2].text = item.get("summary", "")
    doc.add_paragraph()

    # 5. 構成 ― 各案の詳細
    _add_heading(doc, "5. 構成（各案の詳細）", 1)
    for detail in data.get("concept_details", []):
        label = detail.get("label", "")
        _add_heading(doc, f"{label}", 2)

        _add_heading(doc, "企画概要", 3)
        doc.add_paragraph(detail.get("overview", ""))

        # イメージボード（記述 + ダミー枠）
        _add_heading(doc, "イメージボード", 3)
        for ib in detail.get("imageboard", []):
            scene = ib.get("scene", "")
            p = doc.add_paragraph()
            p.add_run(f"{scene}").bold = True
            doc.add_paragraph(ib.get("description", ""))
            _add_image_placeholder(doc, f"{label} / {scene}")

        # 軽い絵コンテ（表 + 画用ダミー枠列）
        _add_heading(doc, "軽い絵コンテ", 3)
        storyboard = detail.get("storyboard", [])
        if storyboard:
            table = doc.add_table(rows=1, cols=5)
            table.style = "Table Grid"
            hdr = table.rows[0].cells
            hdr[0].text = "No."
            hdr[1].text = "画（ダミー枠）"
            hdr[2].text = "ショット"
            hdr[3].text = "動き・内容"
            hdr[4].text = "テロップ/ナレーション"
            for cut in storyboard:
                row = table.add_row().cells
                row[0].text = str(cut.get("cut_no", ""))
                # 画の欄はダミー枠（網掛け）
                _set_cell_shading(row[1], _PLACEHOLDER_SHADE)
                row[1].paragraphs[0].add_run("［画］").font.color.rgb = RGBColor(
                    0x80, 0x80, 0x80
                )
                row[2].text = cut.get("shot", "")
                row[3].text = cut.get("action", "")
                row[4].text = cut.get("telop_or_narration", "")
        doc.add_paragraph()

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
