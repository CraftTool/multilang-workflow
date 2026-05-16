"""
韩语翻译节点 - 将中文内容翻译成韩语
"""
import os
import json
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import TranslateInput, TranslateKoOutput


def translate_ko_node(
    state: TranslateInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> TranslateKoOutput:
    """
    title: 韩语翻译
    desc: 将中文内容翻译成韩语，保持分段结构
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
        segments=json.dumps(state.segments, ensure_ascii=False),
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
        temperature=llm_config.get("temperature", 0.2),
        top_p=llm_config.get("top_p", 0.1),
        max_completion_tokens=llm_config.get("max_completion_tokens", 16384),
        thinking=llm_config.get("thinking", "disabled"),
    )

    # 安全获取文本内容
    if isinstance(response.content, str):
        translation_text = response.content
    elif isinstance(response.content, list):
        text_parts = []
        for item in response.content:
            if isinstance(item, str):
                text_parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))
        translation_text = "\n".join(text_parts)
    else:
        translation_text = str(response.content)

    return TranslateKoOutput(translation_ko=translation_text)