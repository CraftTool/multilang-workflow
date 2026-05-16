"""
术语一致性校验节点 - 检查多语言翻译中的术语一致性
"""
import os
import json
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import TerminologyCheckInput, TerminologyCheckOutput


def terminology_check_node(
    state: TerminologyCheckInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> TerminologyCheckOutput:
    """
    title: 术语一致性校验
    desc: 对比原文和4种语言翻译，检查关键术语在不同语言和段落中的翻译是否一致
    integrations: 大语言模型
    """
    ctx = runtime.context

    # 读取LLM配置
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH", ""), config["metadata"]["llm_cfg"])
    with open(cfg_file, "r") as fd:
        _cfg = json.load(fd)

    llm_config = _cfg.get("config", {})
    sp = _cfg.get("sp", "")
    up = _cfg.get("up", "")

    # 渲染用户提示词
    up_tpl = Template(up)
    user_prompt_content = up_tpl.render(
        content=state.content,
        translation_ja=state.translation_ja,
        translation_ko=state.translation_ko,
        translation_fr=state.translation_fr,
        translation_de=state.translation_de,
    )

    # 调用LLM
    client = LLMClient(ctx=ctx)
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt_content),
    ]

    response = client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.1),
        top_p=llm_config.get("top_p", 0.1),
        max_completion_tokens=llm_config.get("max_completion_tokens", 8192),
        thinking=llm_config.get("thinking", "disabled"),
    )

    # 安全获取文本内容
    if isinstance(response.content, str):
        result_text = response.content
    elif isinstance(response.content, list):
        text_parts = []
        for item in response.content:
            if isinstance(item, str):
                text_parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        result_text = "\n".join(text_parts)
    else:
        result_text = str(response.content)

    # 解析JSON结果
    issues = []
    try:
        json_start = result_text.find("[")
        json_end = result_text.rfind("]")
        if json_start != -1 and json_end != -1:
            json_str = result_text[json_start : json_end + 1]
            parsed = json.loads(json_str)
            if isinstance(parsed, list):
                issues = parsed
    except (json.JSONDecodeError, ValueError):
        pass

    return TerminologyCheckOutput(terminology_issues=issues)