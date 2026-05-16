"""
生成人工审核包节点 - 生成包含翻译和质检结果的人工审核文档（PDF + DOCX + Markdown）
"""
import os
import io
import re
from typing import List, Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import DocumentGenerationClient, DOCXConfig
from coze_coding_dev_sdk.s3 import S3SyncStorage
from weasyprint import HTML as WeasyHTML
from graphs.state import ReviewOutputInput, ReviewOutputOutput


def review_output_node(
    state: ReviewOutputInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> ReviewOutputOutput:
    """
    title: 生成人工审核包
    desc: 生成包含原文、多语言翻译和质检问题的人工审核文档（PDF + DOCX + Markdown 三种格式）
    integrations: 文档生成, 对象存储
    """
    ctx = runtime.context

    # 构建审核文档的Markdown内容
    source_file_name = "source_document"
    if state.source_file and state.source_file.url:
        source_file_name = os.path.basename(state.source_file.url)

    md_lines = [
        "# 多语言翻译人工审核报告",
        "",
        f"**源文件**: {source_file_name}",
        f"**源语言**: 中文",
        f"**目标语言**: 日语、韩语、法语、德语",
        "",
        "---",
        "",
        "## 原文内容",
        "",
        state.content,
        "",
        "---",
        "",
        "## 日语翻译",
        "",
        state.translation_ja or "（无内容）",
        "",
        "---",
        "",
        "## 韩语翻译",
        "",
        state.translation_ko or "（无内容）",
        "",
        "---",
        "",
        "## 法语翻译",
        "",
        state.translation_fr or "（无内容）",
        "",
        "---",
        "",
        "## 德语翻译",
        "",
        state.translation_de or "（无内容）",
        "",
        "---",
        "",
        "## 文化适配检查结果",
        "",
    ]

    if state.cultural_issues:
        md_lines.append(f"共发现 **{len(state.cultural_issues)}** 个文化适配问题：")
        md_lines.append("")
        for issue in state.cultural_issues:
            lang = issue.get("lang", "未知")
            seg_id = issue.get("segment_id", "?")
            issue_text = issue.get("issue", "")
            suggestion = issue.get("suggestion", "")
            severity = issue.get("severity", "low")
            md_lines.append(f"- **[{severity.upper()}] [{lang}] 段落{seg_id}**: {issue_text}")
            md_lines.append(f"  - 建议: {suggestion}")
    else:
        md_lines.append("未发现文化适配问题。")

    md_lines.extend([
        "",
        "---",
        "",
        "## 术语一致性检查结果",
        "",
    ])

    if state.terminology_issues:
        md_lines.append(f"共发现 **{len(state.terminology_issues)}** 个术语一致性问题：")
        md_lines.append("")
        for issue in state.terminology_issues:
            term = issue.get("term", "")
            translations = issue.get("translations", {})
            suggestion = issue.get("suggestion", "")
            severity = issue.get("severity", "low")
            md_lines.append(f"- **[{severity.upper()}] 术语「{term}」**:")
            for lang_code, trans in translations.items():
                md_lines.append(f"  - {lang_code}: {trans}")
            md_lines.append(f"  - 建议: {suggestion}")
    else:
        md_lines.append("未发现术语一致性问题。")

    md_content = "\n".join(md_lines)

    # 初始化对象存储（用于上传 Markdown 和 PDF）
    storage = S3SyncStorage(
        endpoint_url=os.getenv("COZE_BUCKET_ENDPOINT_URL"),
        bucket_name=os.getenv("COZE_BUCKET_NAME"),
        region="cn-beijing",
    )

    # 1. 生成 PDF（用 WeasyPrint，支持中日韩字体）
    html_content = _build_html_document(
        title="多语言翻译人工审核报告",
        body_html=_md_to_html_simple(md_content),
    )
    pdf_buf = io.BytesIO()
    WeasyHTML(string=html_content).write_pdf(pdf_buf)
    pdf_key = storage.upload_file(
        file_content=pdf_buf.getvalue(),
        file_name="translation_review_package.pdf",
        content_type="application/pdf",
    )
    pdf_url = storage.generate_presigned_url(key=pdf_key, expire_time=86400)

    # 2. 生成 DOCX（支持CJK字体）
    docx_config = DOCXConfig(font_name="Noto Sans CJK SC", font_size=11)
    docx_client = DocumentGenerationClient(docx_config=docx_config)
    docx_url = docx_client.create_docx_from_markdown(md_content, "translation_review_package")

    # 3. 生成 Markdown 并上传到对象存储
    md_key = storage.upload_file(
        file_content=md_content.encode("utf-8"),
        file_name="translation_review_package.md",
        content_type="text/markdown",
    )
    md_url = storage.generate_presigned_url(key=md_key, expire_time=86400)

    return ReviewOutputOutput(
        review_package_url=pdf_url,
        review_package_docx_url=docx_url,
        review_package_md_url=md_url,
    )


def _build_html_document(title: str, body_html: str) -> str:
    """构建带样式的完整 HTML 文档"""
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    @page {{ size: A4; margin: 2cm; }}
    body {{
        font-family: 'WenQuanYi Micro Hei', 'Noto Sans CJK SC', 'DejaVu Sans', sans-serif;
        font-size: 11pt;
        line-height: 1.6;
        color: #333;
    }}
    h1 {{ font-size: 18pt; color: #1a1a1a; border-bottom: 2px solid #2c5f8a; padding-bottom: 8px; margin-top: 0; }}
    h2 {{ font-size: 14pt; color: #2c5f8a; margin-top: 20px; }}
    h3 {{ font-size: 12pt; color: #444; margin-top: 16px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
    th, td {{ border: 1px solid #ccc; padding: 6px 10px; text-align: left; }}
    th {{ background-color: #f0f4f8; }}
    code {{ background: #f5f5f5; padding: 2px 5px; border-radius: 3px; }}
    hr {{ border: none; border-top: 1px solid #ddd; margin: 20px 0; }}
    ul {{ margin: 6px 0; padding-left: 20px; }}
    li {{ margin: 3px 0; }}
    p {{ margin: 6px 0; }}
    .issue-high {{ color: #d32f2f; font-weight: bold; }}
    .issue-medium {{ color: #f57c00; font-weight: bold; }}
    .issue-low {{ color: #388e3c; }}
</style>
</head>
<body>
<h1>{title}</h1>
{body_html}
</body>
</html>"""


def _md_to_html_simple(md_text: str) -> str:
    """简单的 Markdown 转 HTML（支持标题、粗体、列表、表格、分隔线）"""
    lines = md_text.split("\n")
    html_parts = []
    in_table = False
    in_list = False

    for line in lines:
        # 分隔线
        if line.strip() == "---":
            if in_table:
                html_parts.append("</tbody></table>")
                in_table = False
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append("<hr>")
            continue

        # 标题
        if line.startswith("### "):
            if in_table:
                html_parts.append("</tbody></table>")
                in_table = False
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append(f"<h3>{line[4:]}</h3>")
            continue
        if line.startswith("## "):
            if in_table:
                html_parts.append("</tbody></table>")
                in_table = False
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append(f"<h2>{line[3:]}</h2>")
            continue
        if line.startswith("# "):
            if in_table:
                html_parts.append("</tbody></table>")
                in_table = False
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append(f"<h1>{line[2:]}</h1>")
            continue

        # 表格
        if line.startswith("|"):
            if not in_table:
                html_parts.append("<table><thead>")
                in_table = True
            cells = [c.strip() for c in line.split("|")[1:-1]]
            # 跳过表头分隔行
            if all(c.replace("-", "").replace(":", "").strip() == "" for c in cells):
                html_parts.append("</thead><tbody>")
                continue
            row_html = "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
            html_parts.append(row_html)
            continue

        if in_table:
            html_parts.append("</tbody></table>")
            in_table = False

        # 列表
        if line.startswith("- "):
            if not in_list:
                html_parts.append("<ul>")
                in_list = True
            text = line[2:]
            text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
            html_parts.append(f"<li>{text}</li>")
            continue
        if line.startswith("  - "):
            text = line[4:]
            text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
            html_parts.append(f"<li style='margin-left:20px;'>{text}</li>")
            continue

        if in_list:
            html_parts.append("</ul>")
            in_list = False

        # 空行
        if line.strip() == "":
            html_parts.append("<br>")
            continue

        # 普通段落
        text = line
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        html_parts.append(f"<p>{text}</p>")

    if in_table:
        html_parts.append("</tbody></table>")
    if in_list:
        html_parts.append("</ul>")

    return "\n".join(html_parts)