"""
EasyArxiv - 极简 ArXiv 论文翻译和处理工具

模块化架构版本：功能分模块，结构清晰，易于维护和扩展

主要功能：
- 从 ArXiv ID 自动下载论文源码
- 智能翻译 LaTeX 文件为中文  
- 自动添加中文支持
- 编译生成中文 PDF 文档
- 完整的流水线处理

使用示例：
    from easyarxiv import EasyArxivProcessor
    
    # 创建处理器实例
    processor = EasyArxivProcessor()
    
    # 处理ArXiv论文
    result = processor.process_arxiv("2308.02324")
    print(f"生成的PDF: {result['pdf_path']}")
    
    # 处理本地目录
    result = processor.process_local("./paper_dir")
    print(f"生成的PDF: {result['pdf_path']}")
    
    # 使用便捷函数
    from easyarxiv import process_arxiv_paper, process_local_directory
    
    result = process_arxiv_paper("2308.02324")
    result = process_local_directory("./paper_dir")
"""

__version__ = "0.3.0"
__author__ = "EasyArxiv Team" 
__email__ = "contact@easyarxiv.com"
__description__ = "极简 ArXiv 论文翻译和处理工具 - 模块化架构版本"

# 导入主要类和函数
from .core import EasyArxivProcessor, process_arxiv_paper, process_local_directory
from .paper import EasyArxivPaper
from .utils import setup_logging
from .latex import (
    LatexCompiler, compile_pdf,
    LatexTranslator, DirectoryTranslator, translate_directory, translate_text,
    tex_to_markdown,
    extract_paper_specific_concepts, build_concept_mapping, materialize_structure, llm_fill_missing_standard,
    essential_keys,
    find_main_tex_file, add_cjk_support, cleanup_temp_files, should_translate_file, has_chinese_characters,
)
from .config import get_config, update_config
from .downloader import download_paper
# 兼容导出（已在 easyarxiv.latex 暴露同名 API），保留旧路径以免破坏用户代码

# 导入异常类
from .exceptions import (
    EasyArxivError, 
    DownloadError, 
    TranslationError, 
    CompilationError,
    ConfigurationError
)

__all__ = [
    # 核心类和函数
    'EasyArxivProcessor',
    'process_arxiv_paper',
    'process_local_directory',
    'EasyArxivPaper',
    
    # 工具函数
    'setup_logging',
    'get_config',
    'update_config',
    
    # 模块功能
    'download_paper',
    'translate_text',
    'translate_directory', 
    'compile_pdf',
    'LatexCompiler',
    'LatexTranslator',
    'DirectoryTranslator',
    'tex_to_markdown',
    'extract_paper_specific_concepts','build_concept_mapping','materialize_structure','llm_fill_missing_standard','essential_keys',
    'find_main_tex_file','add_cjk_support','cleanup_temp_files','should_translate_file','has_chinese_characters',
    
    # 异常类
    'EasyArxivError',
    'DownloadError',
    'TranslationError', 
    'CompilationError',
    'ConfigurationError'
]
