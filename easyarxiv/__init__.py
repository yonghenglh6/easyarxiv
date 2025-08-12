"""
EasyArxiv - 简单易用的 ArXiv 论文翻译和处理工具

一个用于从 ArXiv 下载、翻译并编译论文的 Python 库。
支持自动翻译 LaTeX 源码为中文，并生成高质量的 PDF 文档。

主要功能：
- 从 ArXiv ID 自动下载论文源码
- 智能翻译 LaTeX 文件为中文
- 自动添加中文支持
- 编译生成中文 PDF 文档
- 完整的流水线处理

使用示例：
    from easyarxiv import ArxivPipeline
    
    # 创建流水线实例
    pipeline = ArxivPipeline()
    
    # 处理论文
    result = pipeline.process("2308.02324")
    print(f"生成的PDF: {result['pdf_path']}")
"""

__version__ = "0.1.0"
__author__ = "EasyArxiv Team"
__email__ = "contact@easyarxiv.com"
__description__ = "简单易用的 ArXiv 论文翻译和处理工具"

# 暂时注释掉相对导入，稍后修复
# from .core import ArxivPipeline, LocalPipeline
# from .translator import translate_tex_content, should_translate_file
# from .downloader import download_paper_source
# from .compiler import compile_pdf_document
# from .utils import add_cjk_support, cleanup_temp_files

# __all__ = [
#     'ArxivPipeline',
#     'LocalPipeline', 
#     'translate_tex_content',
#     'should_translate_file',
#     'download_paper_source',
#     'compile_pdf_document',
#     'add_cjk_support',
#     'cleanup_temp_files'
# ]
