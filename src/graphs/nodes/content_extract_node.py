"""
内容提取节点 - 从源文件中提取文本内容并分段
"""
import os
import json
from typing import List, Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ContentExtractInput, ContentExtractOutput
from utils.file.file import FileOps


def content_extract_node(
    state: ContentExtractInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> ContentExtractOutput:
    """
    title: 内容提取
    desc: 从源文件中提取文本内容，并按标题/段落/列表/表格等类型进行分段
    integrations: Fetch URL
    """
    ctx = runtime.context

    # 获取源文件
    source_file = state.source_file
    source_lang = state.source_lang or "zh"

    # 提取文本内容
    full_text = FileOps.extract_text(source_file)

    # 分段处理：按行分割，识别标题、段落、列表、表格等
    lines = full_text.split("\n")
    segments: List[Dict[str, Any]] = []
    seg_id = 0
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if not line:
            i += 1
            continue

        seg_id += 1

        # 检测标题（以 # 开头或全大写短行）
        if line.startswith("#"):
            segments.append({"id": seg_id, "type": "heading", "text": line.lstrip("#").strip()})
            i += 1
        # 检测表格行（包含 | 分隔符）
        elif "|" in line and line.count("|") >= 2:
            table_lines = []
            while i < len(lines) and "|" in lines[i]:
                table_lines.append(lines[i].strip())
                i += 1
            segments.append({"id": seg_id, "type": "table", "text": "\n".join(table_lines)})
        # 检测列表项（以 - * 或数字. 开头）
        elif line.startswith("-") or line.startswith("*") or (len(line) > 2 and line[0].isdigit() and line[1] == "."):
            list_lines = []
            while i < len(lines):
                current = lines[i].strip()
                if current.startswith("-") or current.startswith("*") or (len(current) > 2 and current[0].isdigit() and current[1] == "."):
                    list_lines.append(current)
                    i += 1
                elif current == "":
                    i += 1
                    break
                else:
                    break
            segments.append({"id": seg_id, "type": "list", "text": "\n".join(list_lines)})
        # 普通段落
        else:
            para_lines = [line]
            i += 1
            while i < len(lines):
                next_line = lines[i].strip()
                if next_line == "" or next_line.startswith("#") or next_line.startswith("-") or next_line.startswith("*") or "|" in next_line:
                    break
                if len(next_line) > 2 and next_line[0].isdigit() and next_line[1] == ".":
                    break
                para_lines.append(next_line)
                i += 1
            segments.append({"id": seg_id, "type": "paragraph", "text": "\n".join(para_lines)})

    # 如果没有分段，将全文作为一个段落
    if not segments and full_text.strip():
        segments.append({"id": 1, "type": "paragraph", "text": full_text.strip()})

    return ContentExtractOutput(content=full_text, segments=segments)