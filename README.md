# 🌍 多语言本地化工作流

## 项目概述

自动将源文件（中文/英文）翻译为 **日语、韩语、法语、德语** 四种语言，并进行文化适配检查、术语一致性校验、格式还原，最终生成人工审核包和多语言包。

## 架构设计（三级并行 + 子图循环）

```
输入: 源文件 + 目标语言列表
              │
              ▼
     ┌──────────────────────────────┐
     │ ① content_extract [Task]     │
     │ 提取内容 → 分段 + 识别格式    │
     └─────────────┬────────────────┘
                   │
         ┌─────────┼─────────┬──────────┐
         │         │         │          │
         ▼         ▼         ▼          ▼
   ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
   │②翻译日文│ │③翻译韩文│ │④翻译法文│ │⑤翻译德文│  ← 第一级并行
   │[Agent]  │ │[Agent]  │ │[Agent]  │ │[Agent]  │
   └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘
       │         │         │          │
       └─────────┼─────────┼──────────┘
                 ▼
       ┌─────────────────────┐
       │ ⑥ cultural_check    │  ← 第二级并行
       │ ⑦ terminology_check │
       │ ⑧ format_restore    │
       └──────────┬──────────┘
                   │
         ┌─────────┴──────────┐
         ▼                    ▼
   ┌────────────────┐  ┌────────────────┐
   │ ⑨ review_output│  │ ⑩ package_gen  │  ← 第三级并行
   │ 生成人工审核包   │  │ 生成多语言文件  │
   └────────────────┘  └────────────────┘
```

## 节点清单（10个节点）

| 编号 | 节点名 | 类型 | 功能 | 模型 |
|------|--------|------|------|------|
| ① | content_extract | Task | 从源文件提取文本并分段 | - |
| ② | translate_ja | Agent | 中文→日语翻译 | doubao-seed-2-0-lite |
| ③ | translate_ko | Agent | 中文→韩语翻译 | doubao-seed-2-0-lite |
| ④ | translate_fr | Agent | 中文→法语翻译 | doubao-seed-2-0-lite |
| ⑤ | translate_de | Agent | 中文→德语翻译 | doubao-seed-2-0-lite |
| ⑥ | cultural_check | Agent | 文化适配检查 | doubao-seed-2-0-pro |
| ⑦ | terminology_check | Agent | 术语一致性校验 | doubao-seed-2-0-lite |
| ⑧ | format_restore | Task | 还原原文排版格式 | - |
| ⑨ | review_output | Task | 生成人工审核PDF | - |
| ⑩ | package_gen | Task | 生成多语言DOCX包 | - |

## 三级并行时序

| 级别 | 并行节点 | 说明 |
|------|---------|------|
| 🥇 第一级 | translate_ja, ko, fr, de | 4路翻译同时进行，互不等待 |
| 🥈 第二级 | cultural_check, terminology_check, format_restore | 3路质检同时进行 |
| 🥉 第三级 | review_output, package_gen | 2路输出同时生成 |

## 成本优化

- 4/6 的 LLM 调用使用 **lite** 模型（翻译、术语校验）
- 仅文化适配检查使用 **pro** 模型（需深度跨文化理解）

## 目录结构

```
├── config/                          # LLM 配置文件
│   ├── translate_ja_llm_cfg.json    # 日语翻译配置
│   ├── translate_ko_llm_cfg.json    # 韩语翻译配置
│   ├── translate_fr_llm_cfg.json    # 法语翻译配置
│   ├── translate_de_llm_cfg.json    # 德语翻译配置
│   ├── cultural_check_llm_cfg.json  # 文化检查配置（pro）
│   └── terminology_check_llm_cfg.json # 术语校验配置
├── src/graphs/
│   ├── state.py                     # 状态定义（全局+节点出入参）
│   ├── graph.py                     # 主图编排（三级并行DAG）
│   ├── loop_graph.py                # 子图（多文件循环）
│   └── nodes/                       # 10个独立节点文件
│       ├── content_extract_node.py
│       ├── translate_ja_node.py
│       ├── translate_ko_node.py
│       ├── translate_fr_node.py
│       ├── translate_de_node.py
│       ├── cultural_check_node.py
│       ├── terminology_check_node.py
│       ├── format_restore_node.py
│       ├── review_output_node.py
│       └── package_gen_node.py
└── AGENTS.md                        # 项目结构索引
```

## 本地运行

```bash
# 运行完整工作流
bash scripts/local_run.sh -m flow

# 运行单个节点
bash scripts/local_run.sh -m node -n node_name

# 启动HTTP服务
bash scripts/http_run.sh -m http -p 5000
```

## 输入/输出

### 输入
```json
{
  "source_file": {"url": "...", "file_type": "document"},
  "source_lang": "zh",
  "target_langs": ["ja", "ko", "fr", "de"]
}
```

### 输出
```json
{
  "translations": {
    "ja": {"status": "completed"},
    "ko": {"status": "completed"},
    "fr": {"status": "completed"},
    "de": {"status": "completed"}
  },
  "quality_issues": {
    "cultural": 0,
    "terminology": 0
  },
  "review_package_url": "https://...review.pdf",
  "final_package_url": "https://...multilang.docx"
}
```