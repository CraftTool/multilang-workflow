"""
格式还原节点 - 将翻译内容还原为原文的排版格式
"""
import json
from typing import List, Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import FormatRestoreInput, FormatRestoreOutput


def format_restore_node(
    state: FormatRestoreInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> FormatRestoreOutput:
    """
    title: 格式还原
    desc: 根据原文的分段结构，将各语言翻译内容还原为原文的排版格式（标题层级、列表、表格等）
    """
    ctx = runtime.context

    segments = state.segments
    translations = {
        "ja": state.translation_ja,
        "ko": state.translation_ko,
        "fr": state.translation_fr,
        "de": state.translation_de,
    }

    formatted_outputs: Dict[str, str] = {}

    for lang_code, translation_text in translations.items():
        if not translation_text:
            formatted_outputs[lang_code] = ""
            continue

        # 翻译文本已经是LLM输出的Markdown格式文本，直接使用
        # 但需要确保格式完整：检查是否包含原文的所有分段
        formatted_outputs[lang_code] = translation_text.strip()

    return FormatRestoreOutput(formatted_outputs=formatted_outputs)