"""
多语言本地化工作流 - 主图编排
三级并行架构：
  第一级：4路翻译并行（日/韩/法/德）
  第二级：3路质检并行（文化检查/术语校验/格式还原）
  第三级：2路输出并行（审核包/多语言包）
"""
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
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


# 构建主图
builder = StateGraph(
    GlobalState,
    input_schema=GraphInput,
    output_schema=GraphOutput,
)

# ============================================================
# 添加所有节点
# ============================================================
# 节点① 内容提取（Task）
builder.add_node("content_extract", content_extract_node)

# 节点②~⑤ 4路翻译并行（Agent）
builder.add_node("translate_ja", translate_ja_node, metadata={"type": "agent", "llm_cfg": "config/translate_ja_llm_cfg.json"})
builder.add_node("translate_ko", translate_ko_node, metadata={"type": "agent", "llm_cfg": "config/translate_ko_llm_cfg.json"})
builder.add_node("translate_fr", translate_fr_node, metadata={"type": "agent", "llm_cfg": "config/translate_fr_llm_cfg.json"})
builder.add_node("translate_de", translate_de_node, metadata={"type": "agent", "llm_cfg": "config/translate_de_llm_cfg.json"})

# 节点⑥ 文化适配检查（Agent）
builder.add_node("cultural_check", cultural_check_node, metadata={"type": "agent", "llm_cfg": "config/cultural_check_llm_cfg.json"})

# 节点⑦ 术语一致性校验（Agent）
builder.add_node("terminology_check", terminology_check_node, metadata={"type": "agent", "llm_cfg": "config/terminology_check_llm_cfg.json"})

# 节点⑧ 格式还原（Task）
builder.add_node("format_restore", format_restore_node)

# 节点⑨ 生成人工审核包（Task）
builder.add_node("review_output", review_output_node)

# 节点⑩ 生成多语言包（Task）
builder.add_node("package_gen", package_gen_node)

# ============================================================
# 设置入口点
# ============================================================
builder.set_entry_point("content_extract")

# ============================================================
# 第一级并行：内容提取 → 4路翻译
# ============================================================
builder.add_edge("content_extract", "translate_ja")
builder.add_edge("content_extract", "translate_ko")
builder.add_edge("content_extract", "translate_fr")
builder.add_edge("content_extract", "translate_de")

# ============================================================
# 第二级并行：4路翻译完成 → 3路质检（汇聚点）
# 等待所有翻译完成后，同时启动文化检查、术语校验、格式还原
# ============================================================
builder.add_edge(["translate_ja", "translate_ko", "translate_fr", "translate_de"], "cultural_check")
builder.add_edge(["translate_ja", "translate_ko", "translate_fr", "translate_de"], "terminology_check")
builder.add_edge(["translate_ja", "translate_ko", "translate_fr", "translate_de"], "format_restore")

# ============================================================
# 第三级并行：3路质检完成 → 2路输出（汇聚点）
# 等待所有质检完成后，同时生成审核包和多语言包
# ============================================================
builder.add_edge(["cultural_check", "terminology_check", "format_restore"], "review_output")
builder.add_edge(["cultural_check", "terminology_check", "format_restore"], "package_gen")

# ============================================================
# 输出节点 → END（汇聚点）
# ============================================================
builder.add_edge(["review_output", "package_gen"], END)

# ============================================================
# 编译主图
# ============================================================
main_graph = builder.compile()