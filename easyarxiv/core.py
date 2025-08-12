"""
EasyArxiv 核心模块

提供 ArXiv 论文处理的主要类和功能
"""

import os
import sys
import shutil
from pathlib import Path
from typing import Dict, Optional, Union

from .downloader import download_paper_source
from .translator import translate_directory
from .utils import add_cjk_support, find_main_tex_file, cleanup_temp_files
from .compiler import compile_pdf_document


class ArxivPipeline:
    """
    ArXiv 论文完整处理流水线
    
    从 ArXiv ID 开始，自动完成下载、翻译、编译的全流程
    """
    
    def __init__(
        self,
        download_dir: str = "./downloads",
        workers: int = 16,
        force: bool = False,
        keep_source: bool = False,
        cleanup: bool = True
    ):
        """
        初始化 ArXiv 流水线
        
        Args:
            download_dir: 下载目录
            workers: 翻译并发数
            force: 是否强制处理
            keep_source: 是否保留源码
            cleanup: 是否清理临时文件
        """
        self.download_dir = download_dir
        self.workers = workers
        self.force = force
        self.keep_source = keep_source
        self.cleanup = cleanup
        
    def process(
        self,
        arxiv_id: str,
        output_pdf: Optional[str] = None,
        output_dir: Optional[str] = None
    ) -> Dict[str, Union[str, bool]]:
        """
        处理 ArXiv 论文
        
        Args:
            arxiv_id: ArXiv 论文ID
            output_pdf: 输出PDF文件名
            output_dir: 翻译输出目录
            
        Returns:
            包含处理结果的字典
        """
        result = {
            'arxiv_id': arxiv_id,
            'success': False,
            'pdf_path': None,
            'translated_dir': None,
            'error': None
        }
        
        try:
            # 步骤1: 下载论文源码
            print(f"🔄 处理 ArXiv 论文: {arxiv_id}")
            download_info = download_paper_source(arxiv_id, self.download_dir)
            source_dir = download_info['src_path']
            
            # 步骤2: 翻译论文
            if output_dir is None:
                output_dir = f"{arxiv_id}_translated"
            
            translate_directory(source_dir, output_dir, self.workers)
            result['translated_dir'] = output_dir
            
            # 步骤3: 查找主要tex文件
            main_tex_file = find_main_tex_file(output_dir)
            if not main_tex_file:
                raise Exception(f"在目录 {output_dir} 中未找到主要tex文件")
            
            # 步骤4: 添加中文支持
            add_cjk_support(main_tex_file, force=self.force)
            
            # 步骤5: 编译PDF
            if output_pdf is None:
                output_pdf = f"{arxiv_id}.pdf"
            
            pdf_path = compile_pdf_document(main_tex_file, output_pdf)
            result['pdf_path'] = pdf_path
            
            # 步骤6: 清理
            if self.cleanup:
                cleanup_temp_files(main_tex_file.parent)
            
            if not self.keep_source and os.path.exists(source_dir):
                shutil.rmtree(source_dir)
                
            result['success'] = True
            print(f"✅ 论文 {arxiv_id} 处理完成: {pdf_path}")
            
        except Exception as e:
            result['error'] = str(e)
            print(f"❌ 处理论文 {arxiv_id} 时出错: {e}")
            
        return result


class LocalPipeline:
    """
    本地文件处理流水线
    
    处理本地已有的 LaTeX 文件
    """
    
    def __init__(
        self,
        workers: int = 16,
        force: bool = False,
        cleanup: bool = True
    ):
        """
        初始化本地处理流水线
        
        Args:
            workers: 翻译并发数
            force: 是否强制处理
            cleanup: 是否清理临时文件
        """
        self.workers = workers
        self.force = force
        self.cleanup = cleanup
        
    def process(
        self,
        input_dir: str,
        output_pdf: Optional[str] = None,
        output_dir: Optional[str] = None
    ) -> Dict[str, Union[str, bool]]:
        """
        处理本地 LaTeX 目录
        
        Args:
            input_dir: 输入目录
            output_pdf: 输出PDF文件名
            output_dir: 翻译输出目录
            
        Returns:
            包含处理结果的字典
        """
        result = {
            'input_dir': input_dir,
            'success': False,
            'pdf_path': None,
            'translated_dir': None,
            'error': None
        }
        
        try:
            # 检查输入目录
            if not Path(input_dir).exists():
                raise Exception(f"输入目录不存在: {input_dir}")
            
            # 步骤1: 翻译论文
            if output_dir is None:
                output_dir = f"{input_dir}_translated"
            
            translate_directory(input_dir, output_dir, self.workers)
            result['translated_dir'] = output_dir
            
            # 步骤2: 查找主要tex文件
            main_tex_file = find_main_tex_file(output_dir)
            if not main_tex_file:
                raise Exception(f"在目录 {output_dir} 中未找到主要tex文件")
            
            # 步骤3: 添加中文支持
            add_cjk_support(main_tex_file, force=self.force)
            
            # 步骤4: 编译PDF
            if output_pdf is None:
                output_pdf = f"{Path(input_dir).name}.pdf"
            
            pdf_path = compile_pdf_document(main_tex_file, output_pdf)
            result['pdf_path'] = pdf_path
            
            # 步骤5: 清理
            if self.cleanup:
                cleanup_temp_files(main_tex_file.parent)
                
            result['success'] = True
            print(f"✅ 目录 {input_dir} 处理完成: {pdf_path}")
            
        except Exception as e:
            result['error'] = str(e)
            print(f"❌ 处理目录 {input_dir} 时出错: {e}")
            
        return result
