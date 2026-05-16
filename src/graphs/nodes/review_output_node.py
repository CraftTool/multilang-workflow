"""
生成人工审核包节点 - 生成包含翻译和质检结果的人工审核文档
"""
import os
import json
from typing import List, Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import DocumentGenerationClient, DOCXConfig
from graphs.state import ReviewOutputInput, ReviewOutputOutput


def review_output_node(
    state: ReviewOutputInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> ReviewOutputOutput:
    """
    title: 生成人工审核包
    desc: 生成包含原文、多语言翻译和质检问题的人工审核文档（DOCX格式，支持CJK字体）
    integrations: 文档生成
    """
    ctx = runtime.context

    # 构建审核文档的Markdown内容
    source_file_name = "source_document"
    if state.source_file and state.source_file.url:
        source_file_name = os.path.basename(state.source_file.url)

    md_lines = [
        f"# 多语言翻译人工审核报告",
        f"",
        f"**源文件**: {source_file_name}",
        f"**源语言**: 中文",
        f"**目标语言**: 日语、韩语、法语、德语",
        f"",
        f"---",
        f"",
        f"## 原文内容",
        f"",
        state.content,
        f"",
        f"---",
        f"",
        f"## 日语翻译",
        f"",
        state.translation_ja or "（无内容）",
        f"",
        f"---",
        f"",
        f"## 韩语翻译",
        f"",
        state.translation_ko or "（无内容）",
        f"",
        f"---",
        f"",
        f"## 法语翻译",
        f"",
        state.translation_fr or "（无内容）",
        f"",
        f"---",
        f"",
        f"## 德语翻译",
        f"",
        state.translation_de or "（无内容）",
        f"",
        f"---",
        f"",
        f"## 文化适配检查结果",
        f"",
    ]

    if state.cultural_issues:
        md_lines.append(f"共发现 **{len(state.cultural_issues)}** 个文化适配问题：")
        md_lines.append(f"")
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
        f"",
        f"---",
        f"",
        f"## 术语一致性检查结果",
        f"",
    ])

    if state.terminology_issues:
        md_lines.append(f"共发现 **{len(state.terminology_issues)}** 个术语一致性问题：")
        md_lines.append(f"")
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

    # 使用DOCX格式（支持CJK字体），确保韩语正确渲染
    docx_config = DOCXConfig(font_name="Noto Sans CJK SC", font_size=11)
    client = DocumentGenerationClient(docx_config=docx_config)
    review_url = client.create_docx_from_markdown(md_content, "translation_review_package")

    return ReviewOutputOutput(review_package_url=review_url)