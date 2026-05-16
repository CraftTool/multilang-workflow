"""
多语言本地化工作流 - 子图
用于多文件场景下的循环处理，每个文件走一遍完整流程
"""
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    GlobalState,
    ProcessFileInput,
    ProcessFileOutput,
)
from graphs.nodes.content_extract_node import content_extract_node
from graphs.nodes.translate_ja_node import translate_ja_node
from graphs.nodes.translate_ko_node import translate_ko_node
from graphs.nodes.translate_fr_node import translate_fr_node
from graphs.nodes.translate_de_node import translate_de_node
from graphs.nodes.cultural_check_node import cultural_check_node
from graphs.nodes.terminology_check_node import terminology_check_node
from graphs.nodes.format_restore_node import format_restore_node
from graphs.nodes.review_output_node import review_output_node
from graphs.nodes.package_gen_node import package_gen_node


# 构建子图：处理单个文件的完整流程
sub_builder = StateGraph(
    GlobalState,
    input_schema=ProcessFileInput,
    output_schema=ProcessFileOutput,
)

# 添加所有节点
sub_builder.add_node("content_extract", content_extract_node)
sub_builder.add_node("translate_ja", translate_ja_node, metadata={"type": "agent", "llm_cfg": "config/translate_ja_llm_cfg.json"})
sub_builder.add_node("translate_ko", translate_ko_node, metadata={"type": "agent", "llm_cfg": "config/translate_ko_llm_cfg.json"})
sub_builder.add_node("translate_fr", translate_fr_node, metadata={"type": "agent", "llm_cfg": "config/translate_fr_llm_cfg.json"})
sub_builder.add_node("translate_de", translate_de_node, metadata={"type": "agent", "llm_cfg": "config/translate_de_llm_cfg.json"})
sub_builder.add_node("cultural_check", cultural_check_node, metadata={"type": "agent", "llm_cfg": "config/cultural_check_llm_cfg.json"})
sub_builder.add_node("terminology_check", terminology_check_node, metadata={"type": "agent", "llm_cfg": "config/terminology_check_llm_cfg.json"})
sub_builder.add_node("format_restore", format_restore_node)
sub_builder.add_node("review_output", review_output_node)
sub_builder.add_node("package_gen", package_gen_node)

# 设置入口点
sub_builder.set_entry_point("content_extract")

# 第一级：内容提取 → 4路翻译并行
sub_builder.add_edge("content_extract", "translate_ja")
sub_builder.add_edge("content_extract", "translate_ko")
sub_builder.add_edge("content_extract", "translate_fr")
sub_builder.add_edge("content_extract", "translate_de")

# 第二级：4路翻译完成 → 3路质检并行（汇聚点）
sub_builder.add_edge(["translate_ja", "translate_ko", "translate_fr", "translate_de"], "cultural_check")
sub_builder.add_edge(["translate_ja", "translate_ko", "translate_fr", "translate_de"], "terminology_check")
sub_builder.add_edge(["translate_ja", "translate_ko", "translate_fr", "translate_de"], "format_restore")

# 第三级：3路质检完成 → 2路输出并行（汇聚点）
sub_builder.add_edge(["cultural_check", "terminology_check", "format_restore"], "review_output")
sub_builder.add_edge(["cultural_check", "terminology_check", "format_restore"], "package_gen")

# 输出节点 → END（汇聚点）
sub_builder.add_edge(["review_output", "package_gen"], END)

# 编译子图
sub_graph = sub_builder.compile()


def process_one_file_node(
    state: ProcessFileInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> ProcessFileOutput:
    """
    title: 处理单个文件
    desc: 对单个源文件执行完整的多语言本地化流程：内容提取 → 4路翻译 → 3路质检 → 2路输出
    """
    ctx = runtime.context

    # 调用子图
    result = sub_graph.invoke(state)

    # 构建输出
    source_file_name = ""
    if state.source_file and state.source_file.url:
        source_file_name = state.source_file.url.split("/")[-1]

    translations = {}
    if result.get("formatted_outputs"):
        for lang_code in ["ja", "ko", "fr", "de"]:
            trans_text = result.get("formatted_outputs", {}).get(lang_code, "")
            if trans_text:
                translations[lang_code] = {"status": "completed"}
            else:
                translations[lang_code] = {"status": "no_content"}

    return ProcessFileOutput(
        source_file_name=source_file_name,
        translations=translations,
        cultural_issues=result.get("cultural_issues", []),
        terminology_issues=result.get("terminology_issues", []),
        review_package_url=result.get("review_package_url", ""),
        final_package_url=result.get("final_package_url", ""),
    )