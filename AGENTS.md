## 项目概述
- **名称**: 多语言本地化工作流
- **功能**: 将源文件（中/英）自动翻译为日语、韩语、法语、德语，并进行文化适配检查、术语一致性校验、格式还原，最终生成人工审核包和多语言包

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| content_extract | `nodes/content_extract_node.py` | task | 从源文件中提取文本内容并按标题/段落/列表/表格分段 | - | - |
| translate_ja | `nodes/translate_ja_node.py` | agent | 将中文内容翻译成日语 | - | `config/translate_ja_llm_cfg.json` |
| translate_ko | `nodes/translate_ko_node.py` | agent | 将中文内容翻译成韩语 | - | `config/translate_ko_llm_cfg.json` |
| translate_fr | `nodes/translate_fr_node.py` | agent | 将中文内容翻译成法语 | - | `config/translate_fr_llm_cfg.json` |
| translate_de | `nodes/translate_de_node.py` | agent | 将中文内容翻译成德语 | - | `config/translate_de_llm_cfg.json` |
| cultural_check | `nodes/cultural_check_node.py` | agent | 检查4路翻译中的文化适配问题 | - | `config/cultural_check_llm_cfg.json` |
| terminology_check | `nodes/terminology_check_node.py` | agent | 检查4路翻译中的术语一致性 | - | `config/terminology_check_llm_cfg.json` |
| format_restore | `nodes/format_restore_node.py` | task | 根据原文分段结构还原各语言翻译格式 | - | - |
| review_output | `nodes/review_output_node.py` | task | 生成包含原文+翻译+质检结果的人工审核PDF | - | - |
| package_gen | `nodes/package_gen_node.py` | task | 生成包含所有语言翻译的DOCX多语言包 | - | - |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

### 子图清单
| 子图名 | 文件位置 | 功能描述 | 被调用节点 |
|-------|---------|------|---------|
| process_one_file | `graphs/loop_graph.py` | 对单个文件执行完整的多语言本地化流程（10节点三级并行） | 主图循环调用 |

### 三级并行架构
| 级别 | 并行节点 | 汇聚条件 |
|-----|---------|---------|
| 第一级 | translate_ja, translate_ko, translate_fr, translate_de | 4路翻译全部完成 |
| 第二级 | cultural_check, terminology_check, format_restore | 3路质检全部完成 |
| 第三级 | review_output, package_gen | 2路输出全部完成 |

### 技能使用
- 节点 `translate_ja/ko/fr/de` 使用大语言模型技能（doubao-seed-2-0-lite-260215）
- 节点 `cultural_check` 使用大语言模型技能（doubao-seed-2-0-pro-260215）
- 节点 `terminology_check` 使用大语言模型技能（doubao-seed-2-0-lite-260215）
- 节点 `content_extract` 使用 Fetch URL 技能
- 节点 `review_output` 使用文档生成技能（PDF）
- 节点 `package_gen` 使用文档生成技能（DOCX）