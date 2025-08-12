"""
EasyArxiv 工具函数模块
"""

import re
import logging
from pathlib import Path
from typing import Optional

from .config import get_config
from .exceptions import FileNotFoundError


# ============================================================================
# 日志配置
# ============================================================================

logger = logging.getLogger('easyarxiv')


def setup_logging(level: int = None) -> None:
    """设置统一的日志系统"""
    if level is None:
        level = get_config().log_level
    
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)


# ============================================================================
# 文件处理工具
# ============================================================================

def find_main_tex_file(directory: Path) -> Path:
    """查找目录中的主tex文件"""
    tex_files = list(directory.glob("*.tex"))
    
    if not tex_files:
        raise FileNotFoundError(f"在目录 {directory} 中未找到tex文件")
    
    # 优先查找包含 \documentclass 的文件
    for tex_file in tex_files:
        try:
            content = tex_file.read_text(encoding='utf-8')
            if '\\documentclass' in content:
                return tex_file
        except Exception:
            continue
    
    # 如果没找到，返回第一个tex文件
    return tex_files[0]


def should_translate_file(filename: str) -> bool:
    """判断文件是否需要翻译"""
    return filename.lower().endswith('.tex')


def cleanup_temp_files(directory: Path) -> None:
    """清理LaTeX编译产生的临时文件"""
    config = get_config()
    if not config.cleanup_temp_files:
        return
    
    logger.info("清理临时文件")
    
    temp_extensions = ['.aux', '.log', '.out', '.bbl', '.blg', '.toc', '.lof', '.lot']
    cleaned_count = 0
    
    for ext in temp_extensions:
        for temp_file in directory.glob(f"*{ext}"):
            try:
                temp_file.unlink()
                cleaned_count += 1
                logger.debug(f"删除临时文件: {temp_file.name}")
            except Exception as e:
                logger.warning(f"删除 {temp_file.name} 失败: {e}")
    
    if cleaned_count > 0:
        logger.info(f"已清理 {cleaned_count} 个临时文件")


# ============================================================================
# LaTeX处理工具
# ============================================================================

def add_cjk_support(tex_file: Path) -> None:
    """为LaTeX文件添加CJK支持"""
    logger.info(f"为 {tex_file.name} 添加中文支持")
    
    content = tex_file.read_text(encoding='utf-8')
    
    # 检查是否已有CJK支持
    if '\\usepackage{CJKutf8}' in content and '\\begin{CJK}' in content:
        logger.info("已存在CJK支持，跳过")
        return
    
    original_content = content
    
    # 添加CJK包
    if '\\usepackage{CJKutf8}' not in content:
        # 在documentclass后添加
        content = re.sub(
            r'(\\documentclass\{[^}]+\})',
            r'\1\n\\usepackage{CJKutf8}',
            content
        )
        logger.debug("添加CJKutf8包")
    
    # 添加CJK环境
    if '\\begin{CJK}' not in content:
        content = re.sub(
            r'(\\begin\{document\})',
            r'\1\n\\begin{CJK}{UTF8}{gbsn}',
            content
        )
        content = re.sub(
            r'(\\end\{document\})',
            r'\\end{CJK}\n\1',
            content
        )
        logger.debug("添加CJK环境")
    
    # 只有内容发生变化时才写入文件
    if content != original_content:
        tex_file.write_text(content, encoding='utf-8')
        logger.info("CJK支持添加完成")
    else:
        logger.info("文件已包含完整的CJK支持")


def has_chinese_characters(content: str) -> bool:
    """检查内容是否包含中文字符"""
    for char in content:
        if 0x4e00 <= ord(char) <= 0x9fff:
            return True
    return False
