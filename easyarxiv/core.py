"""
EasyArxiv 核心处理模块
"""

import shutil
import tempfile
import logging
from pathlib import Path
from typing import Dict, Optional, Union

from .config import get_config
from .downloader import download_paper
from .translator import translate_directory
from .compiler import compile_pdf
from .utils import find_main_tex_file, add_cjk_support, cleanup_temp_files
from .exceptions import EasyArxivError


logger = logging.getLogger('easyarxiv.core')


class EasyArxivProcessor:
    """EasyArxiv主处理器，协调各个模块完成完整流程"""
    
    def __init__(self, **config_overrides):
        """
        初始化处理器
        
        Args:
            **config_overrides: 配置覆盖参数
        """
        # 更新配置
        from .config import update_config
        if config_overrides:
            update_config(**config_overrides)
        
        self.config = get_config()
        logger.info("EasyArxiv处理器已初始化")
    
    def process_arxiv(self, arxiv_id: str, output_pdf: Optional[str] = None) -> Dict[str, Union[str, bool]]:
        """
        处理ArXiv论文的完整流程
        
        Args:
            arxiv_id: ArXiv论文ID
            output_pdf: 输出PDF文件名
            
        Returns:
            包含处理结果的字典
        """
        logger.info(f"开始处理ArXiv论文: {arxiv_id}")
        
        try:
            # 步骤1: 下载论文源码 -> outputs/<id>/source
            source_dir = download_paper(arxiv_id)
            
            # 步骤2: 翻译论文 -> outputs/<id>/source_cn
            paper_root = get_config().base_output_dir / arxiv_id
            translated_dir = paper_root / 'source_cn'
            translate_directory(source_dir, translated_dir)
            
            # 步骤3-5: 编译PDF
            target_pdf_name = output_pdf or f"{arxiv_id}_cn.pdf"
            pdf_path = self._compile_workflow(translated_dir, target_pdf_name)
            
            # 步骤6: 清理
            self._cleanup_workflow(source_dir, translated_dir)
            
            result = {
                'success': True,
                'arxiv_id': arxiv_id,
                'pdf_path': str(pdf_path),
                'translated_dir': str(translated_dir)
            }
            
            logger.info(f"ArXiv论文 {arxiv_id} 处理完成")
            return result
            
        except Exception as e:
            logger.error(f"处理ArXiv论文 {arxiv_id} 失败: {e}")
            return {
                'success': False,
                'arxiv_id': arxiv_id,
                'error': str(e)
            }
    
    def process_local(self, input_dir: Union[str, Path], output_pdf: Optional[str] = None) -> Dict[str, Union[str, bool]]:
        """
        处理本地LaTeX目录的完整流程
        
        Args:
            input_dir: 输入目录路径
            output_pdf: 输出PDF文件名
            
        Returns:
            包含处理结果的字典
        """
        input_path = Path(input_dir)
        logger.info(f"开始处理本地目录: {input_path}")
        
        if not input_path.exists():
            error_msg = f"输入目录不存在: {input_path}"
            logger.error(error_msg)
            return {
                'success': False,
                'input_dir': str(input_path),
                'error': error_msg
            }
        
        try:
            # 步骤1: 翻译论文
            paper_root = get_config().base_output_dir / input_path.name
            paper_root.mkdir(parents=True, exist_ok=True)
            translated_dir = paper_root / 'source_cn'
            translate_directory(input_path, translated_dir)
            
            # 步骤2-4: 编译PDF
            pdf_path = self._compile_workflow(translated_dir, output_pdf or f"{input_path.name}_cn.pdf")
            
            # 步骤5: 清理
            cleanup_temp_files(translated_dir)
            
            result = {
                'success': True,
                'input_dir': str(input_path),
                'pdf_path': str(pdf_path),
                'translated_dir': str(translated_dir)
            }
            
            logger.info(f"本地目录 {input_path} 处理完成")
            return result
            
        except Exception as e:
            logger.error(f"处理本地目录 {input_path} 失败: {e}")
            return {
                'success': False,
                'input_dir': str(input_path),
                'error': str(e)
            }
    
    def _compile_workflow(self, translated_dir: Path, output_pdf: str) -> Path:
        """编译工作流程"""
        # 查找主tex文件
        main_tex = find_main_tex_file(translated_dir)
        logger.info(f"找到主tex文件: {main_tex}")
        
        # 添加CJK支持
        add_cjk_support(main_tex)
        
        # 编译PDF
        pdf_path = compile_pdf(main_tex, output_pdf)
        
        return pdf_path
    
    def _cleanup_workflow(self, source_dir: Path, translated_dir: Path):
        """清理工作流程"""
        # 清理临时文件
        cleanup_temp_files(translated_dir)
        
        # 根据配置决定是否保留源码，仅删除我们控制下的下载目录
        if not self.config.keep_source and source_dir.exists():
            # 对于测试或用户提供的临时目录，也允许删除（以当前工作目录为根的相对路径）
            should_delete = False
            try:
                if source_dir.is_relative_to(self.config.base_output_dir) or source_dir.is_relative_to(self.config.download_dir):
                    should_delete = True
            except Exception:
                base_str = str(self.config.base_output_dir.resolve())
                down_str = str(self.config.download_dir.resolve())
                src_str = str(source_dir.resolve())
                if src_str.startswith(base_str) or src_str.startswith(down_str):
                    should_delete = True
            # 不再删除系统临时目录或当前工作目录下的任意路径，避免测试/用户目录被误删
            if should_delete:
                logger.info(f"删除源码目录: {source_dir}")
                shutil.rmtree(source_dir)
            else:
                logger.debug(f"跳过删除非受控源码目录: {source_dir}")


# 便捷函数
def process_arxiv_paper(arxiv_id: str, output_pdf: Optional[str] = None, **config) -> Dict[str, Union[str, bool]]:
    """
    处理ArXiv论文的便捷函数
    
    Args:
        arxiv_id: ArXiv论文ID
        output_pdf: 输出PDF文件名
        **config: 配置参数
        
    Returns:
        处理结果字典
    """
    processor = EasyArxivProcessor(**config)
    return processor.process_arxiv(arxiv_id, output_pdf)


def process_local_directory(input_dir: Union[str, Path], output_pdf: Optional[str] = None, **config) -> Dict[str, Union[str, bool]]:
    """
    处理本地目录的便捷函数
    
    Args:
        input_dir: 输入目录路径
        output_pdf: 输出PDF文件名
        **config: 配置参数
        
    Returns:
        处理结果字典
    """
    processor = EasyArxivProcessor(**config)
    return processor.process_local(input_dir, output_pdf)

