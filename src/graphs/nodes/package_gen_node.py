"""
生成多语言包节点 - 生成最终的多语言翻译包（DOCX + PDF + Markdown）
"""
import os
import io
import re
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import DocumentGenerationClient, DOCXConfig
from coze_coding_dev_sdk.s3 import S3SyncStorage
from weasyprint import HTML as WeasyHTML
from graphs.state import PackageGenInput, PackageGenOutput


def package_gen_node(
    state: PackageGenInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> PackageGenOutput:
    """
    title: 生成多语言包
    desc: 将格式化后的多语言翻译生成最终文档包（DOCX + PDF + Markdown 三种格式）
    integrations: 文档生成, 对象存储
    """
    ctx = runtime.context

    source_file_name = "source_document"
    if state.source_file and state.source_file.url:
        source_file_name = os.path.basename(state.source_file.url)

    formatted = state.formatted_outputs or {}

    # 构建多语言包的 Markdown 内容
    md_lines = [
        f"# 多语言翻译包 - {source_file_name}",
        "",
        f"**源文件**: {source_file_name}",
        f"**源语言**: 中文",
        f"**目标语言**: 日语、韩语、法语、德语",
        "",
        "---",
        "",
    ]

    lang_names = {
        "ja": "日本語 (Japanese)",
        "ko": "한국어 (Korean)",
        "fr": "Français (French)",
        "de": "Deutsch (German)",
    }

    for lang_code, lang_name in lang_names.items():
        translation = formatted.get(lang_code, "")
        if translation:
            md_lines.append(f"## {lang_name}")
            md_lines.append("")
            md_lines.append(translation)
            md_lines.append("")
            md_lines.append("---")
            md_lines.append("")

    md_content = "\n".join(md_lines)

    # 初始化对象存储
    storage = S3SyncStorage(
        endpoint_url=os.getenv("COZE_BUCKET_ENDPOINT_URL"),
        bucket_name=os.getenv("COZE_BUCKET_NAME"),
        region="cn-beijing",
    )

    # 1. 生成 DOCX（支持CJK字体）
    docx_config = DOCXConfig(font_name="Noto Sans CJK SC", font_size=11)
    docx_client = DocumentGenerationClient(docx_config=docx_config)
    docx_url = docx_client.create_docx_from_markdown(md_content, "multilang_package")

    # 2. 生成 PDF（用 WeasyPrint，支持中日韩字体）
    html_content = _build_html_document(
        title=f"多语言翻译包 - {source_file_name}",
        body_html=_md_to_html_simple(md_content),
    )
    pdf_buf = io.BytesIO()
    WeasyHTML(string=html_content).write_pdf(pdf_buf)
    pdf_key = storage.upload_file(
        file_content=pdf_buf.getvalue(),
        file_name="multilang_package.pdf",
        content_type="application/pdf",
    )
    pdf_url = storage.generate_presigned_url(key=pdf_key, expire_time=86400)

    # 3. 生成 Markdown 并上传到对象存储
    md_key = storage.upload_file(
        file_content=md_content.encode("utf-8"),
        file_name="multilang_package.md",
        content_type="text/markdown",
    )
    md_url = storage.generate_presigned_url(key=md_key, expire_time=86400)

    return PackageGenOutput(
        final_package_url=docx_url,
        final_package_pdf_url=pdf_url,
        final_package_md_url=md_url,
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
    hr {{ border: none; border-top: 1px solid #ddd; margin: 20px 0; }}
    ul {{ margin: 6px 0; padding-left: 20px; }}
    li {{ margin: 3px 0; }}
    p {{ margin: 6px 0; }}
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
        if line.strip() == "---":
            if in_table:
                html_parts.append("</tbody></table>")
                in_table = False
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append("<hr>")
            continue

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

        if line.startswith("|"):
            if not in_table:
                html_parts.append("<table><thead>")
                in_table = True
            cells = [c.strip() for c in line.split("|")[1:-1]]
            if all(c.replace("-", "").replace(":", "").strip() == "" for c in cells):
                html_parts.append("</thead><tbody>")
                continue
            row_html = "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
            html_parts.append(row_html)
            continue

        if in_table:
            html_parts.append("</tbody></table>")
            in_table = False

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

        if line.strip() == "":
            html_parts.append("<br>")
            continue

        text = line
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        html_parts.append(f"<p>{text}</p>")

    if in_table:
        html_parts.append("</tbody></table>")
    if in_list:
        html_parts.append("</ul>")

    return "\n".join(html_parts)