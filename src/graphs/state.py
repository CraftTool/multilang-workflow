"""
多语言本地化工作流 - 状态定义
包含全局状态、图出入参、10个节点独立出入参
"""
from typing import List, Dict, Optional, Any, Literal
from pydantic import BaseModel, Field
from utils.file.file import File


# ============================================================
# 全局状态（LangGraph 自动合并节点输出）
# ============================================================
class GlobalState(BaseModel):
    """全局过程状态"""
    source_file: File = Field(default=None, description="源文件")
    source_lang: str = Field(default="zh", description="源语言")
    target_langs: List[str] = Field(default=["ja", "ko", "fr", "de"], description="目标语言列表")
    content: str = Field(default="", description="提取的源文件文本内容")
    segments: List[dict] = Field(default=[], description="分段后的内容结构")
    translation_ja: str = Field(default="", description="日语翻译结果")
    translation_ko: str = Field(default="", description="韩语翻译结果")
    translation_fr: str = Field(default="", description="法语翻译结果")
    translation_de: str = Field(default="", description="德语翻译结果")
    cultural_issues: List[dict] = Field(default=[], description="文化适配问题列表")
    terminology_issues: List[dict] = Field(default=[], description="术语一致性问题列表")
    formatted_outputs: dict = Field(default={}, description="格式化后的多语言输出")
    review_package_url: str = Field(default="", description="人工审核包下载链接（PDF）")
    review_package_docx_url: str = Field(default="", description="人工审核包下载链接（DOCX）")
    review_package_md_url: str = Field(default="", description="人工审核包下载链接（Markdown）")
    final_package_url: str = Field(default="", description="最终多语言包下载链接（DOCX）")
    final_package_pdf_url: str = Field(default="", description="最终多语言包下载链接（PDF）")
    final_package_md_url: str = Field(default="", description="最终多语言包下载链接（Markdown）")


# ============================================================
# 图输入/输出
# ============================================================
class GraphInput(BaseModel):
    """工作流输入"""
    source_file: File = Field(..., description="源文件（支持 docx/pdf/txt 等）")
    source_lang: str = Field(default="zh", description="源语言代码，如 zh/en")
    target_langs: List[str] = Field(default=["ja", "ko", "fr", "de"], description="目标语言列表")


class GraphOutput(BaseModel):
    """工作流输出"""
    source_file: str = Field(default="", description="源文件名")
    source_lang: str = Field(default="zh", description="源语言")
    target_langs: List[str] = Field(default=[], description="目标语言列表")
    translations: dict = Field(default={}, description="各语言翻译文件下载链接")
    quality_issues: dict = Field(default={}, description="质检问题统计")
    review_package_url: str = Field(default="", description="人工审核包下载链接（PDF）")
    review_package_docx_url: str = Field(default="", description="人工审核包下载链接（DOCX）")
    review_package_md_url: str = Field(default="", description="人工审核包下载链接（Markdown）")
    final_package_url: str = Field(default="", description="最终多语言包下载链接（DOCX）")
    final_package_pdf_url: str = Field(default="", description="最终多语言包下载链接（PDF）")
    final_package_md_url: str = Field(default="", description="最终多语言包下载链接（Markdown）")


# ============================================================
# 子图输入/输出（多文件循环）
# ============================================================
class ProcessFileInput(BaseModel):
    """子图：处理单个文件的输入"""
    source_file: File = Field(..., description="源文件")
    source_lang: str = Field(default="zh", description="源语言")
    target_langs: List[str] = Field(default=["ja", "ko", "fr", "de"], description="目标语言列表")


class ProcessFileOutput(BaseModel):
    """子图：处理单个文件的输出"""
    source_file_name: str = Field(..., description="源文件名")
    translations: dict = Field(..., description="各语言翻译结果")
    cultural_issues: List[dict] = Field(default=[], description="文化适配问题")
    terminology_issues: List[dict] = Field(default=[], description="术语一致性问题")
    review_package_url: str = Field(default="", description="审核包链接")
    final_package_url: str = Field(default="", description="最终包链接")


# ============================================================
# 节点① content_extract - 内容提取
# ============================================================
class ContentExtractInput(BaseModel):
    """内容提取节点输入"""
    source_file: File = Field(..., description="源文件")
    source_lang: str = Field(default="zh", description="源语言")


class ContentExtractOutput(BaseModel):
    """内容提取节点输出"""
    content: str = Field(..., description="提取的源文件文本内容")
    segments: List[dict] = Field(..., description="分段后的内容结构，每段包含 id/type/text")


# ============================================================
# 节点②~⑤ 翻译节点
# ============================================================
class TranslateInput(BaseModel):
    """翻译节点输入"""
    content: str = Field(..., description="待翻译的文本内容")
    segments: List[dict] = Field(..., description="分段内容结构")


class TranslateJaOutput(BaseModel):
    """日语翻译节点输出"""
    translation_ja: str = Field(..., description="日语翻译结果（保持分段结构）")


class TranslateKoOutput(BaseModel):
    """韩语翻译节点输出"""
    translation_ko: str = Field(..., description="韩语翻译结果（保持分段结构）")


class TranslateFrOutput(BaseModel):
    """法语翻译节点输出"""
    translation_fr: str = Field(..., description="法语翻译结果（保持分段结构）")


class TranslateDeOutput(BaseModel):
    """德语翻译节点输出"""
    translation_de: str = Field(..., description="德语翻译结果（保持分段结构）")


# ============================================================
# 节点⑥ cultural_check - 文化适配检查
# ============================================================
class CulturalCheckInput(BaseModel):
    """文化适配检查节点输入"""
    translation_ja: str = Field(..., description="日语翻译")
    translation_ko: str = Field(..., description="韩语翻译")
    translation_fr: str = Field(..., description="法语翻译")
    translation_de: str = Field(..., description="德语翻译")


class CulturalCheckOutput(BaseModel):
    """文化适配检查节点输出"""
    cultural_issues: List[dict] = Field(..., description="文化适配问题列表，每项含 lang/segment_id/issue/suggestion/severity")


# ============================================================
# 节点⑦ terminology_check - 术语一致性校验
# ============================================================
class TerminologyCheckInput(BaseModel):
    """术语一致性校验节点输入"""
    content: str = Field(..., description="原文内容")
    translation_ja: str = Field(..., description="日语翻译")
    translation_ko: str = Field(..., description="韩语翻译")
    translation_fr: str = Field(..., description="法语翻译")
    translation_de: str = Field(..., description="德语翻译")


class TerminologyCheckOutput(BaseModel):
    """术语一致性校验节点输出"""
    terminology_issues: List[dict] = Field(..., description="术语不一致问题列表，每项含 term/translations/suggestion/severity")


# ============================================================
# 节点⑧ format_restore - 格式还原
# ============================================================
class FormatRestoreInput(BaseModel):
    """格式还原节点输入"""
    segments: List[dict] = Field(..., description="原文分段结构")
    translation_ja: str = Field(..., description="日语翻译")
    translation_ko: str = Field(..., description="韩语翻译")
    translation_fr: str = Field(..., description="法语翻译")
    translation_de: str = Field(..., description="德语翻译")


class FormatRestoreOutput(BaseModel):
    """格式还原节点输出"""
    formatted_outputs: dict = Field(..., description="格式化后的多语言输出，key为语言代码，value为格式化文本")


# ============================================================
# 节点⑨ review_output - 生成人工审核包
# ============================================================
class ReviewOutputInput(BaseModel):
    """生成审核包节点输入"""
    source_file: File = Field(..., description="源文件")
    content: str = Field(..., description="原文内容")
    translation_ja: str = Field(..., description="日语翻译")
    translation_ko: str = Field(..., description="韩语翻译")
    translation_fr: str = Field(..., description="法语翻译")
    translation_de: str = Field(..., description="德语翻译")
    cultural_issues: List[dict] = Field(default=[], description="文化适配问题")
    terminology_issues: List[dict] = Field(default=[], description="术语一致性问题")


class ReviewOutputOutput(BaseModel):
    """生成审核包节点输出"""
    review_package_url: str = Field(..., description="人工审核包下载链接（PDF）")
    review_package_docx_url: str = Field(..., description="人工审核包下载链接（DOCX）")
    review_package_md_url: str = Field(..., description="人工审核包下载链接（Markdown）")


# ============================================================
# 节点⑩ package_gen - 生成多语言包
# ============================================================
class PackageGenInput(BaseModel):
    """生成多语言包节点输入"""
    formatted_outputs: dict = Field(..., description="格式化后的多语言输出")
    source_file: File = Field(..., description="源文件")


class PackageGenOutput(BaseModel):
    """生成多语言包节点输出"""
    final_package_url: str = Field(..., description="最终多语言包下载链接（DOCX）")
    final_package_pdf_url: str = Field(..., description="最终多语言包下载链接（PDF）")
    final_package_md_url: str = Field(..., description="最终多语言包下载链接（Markdown）")