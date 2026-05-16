"""
生成多语言包节点 - 生成各语言翻译的最终文档
"""
import os
import json
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import DocumentGenerationClient
from graphs.state import PackageGenInput, PackageGenOutput


def package_gen_node(
    state: PackageGenInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> PackageGenOutput:
    """
    title: 生成多语言包
    desc: 将各语言翻译内容生成为独立的DOCX文档，并上传到对象存储
    integrations: 文档生成
    """
    ctx = runtime.context

    source_file_name = "document"
    if state.source_file and state.source_file.url:
        source_file_name = os.path.basename(state.source_file.url)
        name_parts = os.path.splitext(source_file_name)
        if name_parts:
            source_file_name = name_parts[0]

    formatted_outputs = state.formatted_outputs
    client = DocumentGenerationClient()

    lang_names = {
        "ja": "日本語 (Japanese)",
        "ko": "한국어 (Korean)",
        "fr": "Français (French)",
        "de": "Deutsch (German)",
    }

    # 构建一个包含所有语言翻译的综合文档
    # 每种语言独立成章，保持原文的Markdown排版
    md_lines = [
        f"# 多语言翻译包 - {source_file_name}",
        "",
        "---",
        "",
    ]

    for lang_code, lang_name in lang_names.items():
        translation_text = formatted_outputs.get(lang_code, "")
        if translation_text:
            md_lines.extend([
                f"## {lang_name}",
                "",
                translation_text,
                "",
                "---",
                "",
            ])

    md_content = "\n".join(md_lines)

    # 生成DOCX文档
    final_url = client.create_docx_from_markdown(
        md_content,
        f"multilang_package_{source_file_name}",
    )

    return PackageGenOutput(final_package_url=final_url)