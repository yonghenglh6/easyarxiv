"""
EasyArxiv 工具函数模块
"""

import re
import logging
from pathlib import Path
from typing import Optional

import shutil as _shutil
from .config import get_config, update_config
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
    """查找目录中的主tex文件，使用改进的启发式算法（递归）。"""
    # 递归搜索更稳健，兼容子目录结构
    tex_files = list(directory.rglob("*.tex"))
    
    if not tex_files:
        raise FileNotFoundError(f"在目录 {directory} 中未找到tex文件")
    
    # 第一步：查找包含 \documentclass 的文件
    documentclass_files = []
    for tex_file in tex_files:
        try:
            content = tex_file.read_text(encoding='utf-8')
            if '\\documentclass' in content:
                documentclass_files.append(tex_file)
        except (OSError, UnicodeDecodeError):
            continue
    
    # 如果只有一个包含documentclass的文件，直接返回
    if len(documentclass_files) == 1:
        return documentclass_files[0]
    
    # 如果有多个包含documentclass的文件，使用启发式规则
    if len(documentclass_files) > 1:
        logger.debug(f"发现多个候选主文件: {[f.name for f in documentclass_files]}")
        return _choose_best_main_tex_file(documentclass_files)
    
    # 如果没有包含documentclass的文件，按优先级排序
    logger.debug("未找到包含documentclass的文件，使用文件名启发式规则")
    return _choose_best_main_tex_file(tex_files)


def _choose_best_main_tex_file(tex_files: list[Path]) -> Path:
    """
    从候选文件中选择最可能的主文件
    基于65个真实歧义案例分析的改进启发式规则
    """
    import re
    
    # 1. 最高优先级文件名（最常见的）
    top_priority_names = [
        'main.tex',          # 最常见的主文件名 (48/65 cases)
        'paper.tex',         # 论文主文件
    ]
    
    # 按最高优先级查找
    for priority_name in top_priority_names:
        for tex_file in tex_files:
            if tex_file.name == priority_name:
                logger.debug(f"根据最高优先级选择: {tex_file.name}")
                return tex_file
    
    # 2. 数字开头的文件（可能是ArXiv ID 或 arXiv风格命名）
    arxiv_files = []
    for tex_file in tex_files:
        if tex_file.name[0].isdigit():
            arxiv_files.append(tex_file)
    
    if arxiv_files:
        # 选择最短的ArXiv文件名
        result = min(arxiv_files, key=lambda f: (len(f.name), f.name))
        logger.debug(f"根据ArXiv ID选择: {result.name}")
        return result
    
    # 3. 其他高优先级文件名
    other_priority_names = [
        'article.tex',       # 文章主文件
        'document.tex',      # 文档主文件
        'thesis.tex',        # 论文主文件
        'report.tex',        # 报告主文件
    ]
    
    # 按其他优先级查找
    for priority_name in other_priority_names:
        for tex_file in tex_files:
            if tex_file.name == priority_name:
                logger.debug(f"根据优先级选择: {tex_file.name}")
                return tex_file
    
    # 4. 包含'main'但不以'_'开头且不包含'anon'或'copy'的文件
    smart_main_files = []
    for tex_file in tex_files:
        name_lower = tex_file.name.lower()
        if ('main' in name_lower and 
            not tex_file.name.startswith('_') and
            'anon' not in name_lower and
            'copy' not in name_lower):
            smart_main_files.append(tex_file)
    
    if smart_main_files:
        result = min(smart_main_files, key=lambda f: (len(f.name), f.name))
        logger.debug(f"根据智能main规则选择: {result.name}")
        return result
    
    # 5. 排除规则：大幅降低优先级的文件
    excluded_patterns = [
        r'rebuttal.*\.tex$',      # 回复文件 (33 instances)
        r'.*suppl.*\.tex$',       # 补充材料 (suppl/supplement)
        r'.*supplement.*\.tex$',   # 补充材料
        r'.*template.*\.tex$',    # 模板文件
        r'appendix.*\.tex$',      # 附录
        r'.*title.*\.tex$',       # 标题页
        r'.*_anon\.tex$',         # 匿名版本
        r'.*_copy\.tex$',         # 复制版本
        r'preamble\.tex$',        # 导言区
        r'abstract\.tex$',        # 摘要
        r'cover\.tex$',           # 封面
        r'supply\.tex$',          # 供应文件
    ]
    
    # 过滤掉被排除的文件
    filtered_files = []
    for tex_file in tex_files:
        is_excluded = False
        for pattern in excluded_patterns:
            if re.search(pattern, tex_file.name, re.IGNORECASE):
                is_excluded = True
                break
        if not is_excluded:
            filtered_files.append(tex_file)
    
    # 6. 会议模板优先级处理：在剩余文件中，具体会议模板优于通用模板
    if filtered_files:
        conference_files = []
        general_files = []
        
        for tex_file in filtered_files:
            name_lower = tex_file.name.lower()
            # 检查是否是具体的会议模板
            if any(conf in name_lower for conf in ['neurips', 'iclr', 'acl', 'iccv', 'colm', 'icml', 'nips']):
                conference_files.append(tex_file)
            else:
                general_files.append(tex_file)
        
        # 优先选择具体会议模板
        if conference_files:
            result = min(conference_files, key=lambda f: (len(f.name), f.name))
            logger.debug(f"根据会议模板选择: {result.name}")
            return result
        
        # 否则从一般文件中选择最短的
        if general_files:
            result = min(general_files, key=lambda f: (len(f.name), f.name))
            logger.debug(f"过滤后选择: {result.name}")
            return result
    
    # 7. 如果所有文件都被过滤了，从原始列表中选择最短的
    result = min(tex_files, key=lambda f: (len(f.name), f.name))
    logger.debug(f"回退选择: {result.name}")
    return result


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
            except OSError as e:
                logger.warning(f"删除 {temp_file.name} 失败: {e}")
    
    if cleaned_count > 0:
        logger.info(f"已清理 {cleaned_count} 个临时文件")


# ============================================================================
# LaTeX处理工具
# ============================================================================

def add_cjk_support(tex_file: Path) -> None:
    """为LaTeX文件添加CJK支持。
    规则调整：无论是否检测到中文，都注入 CJKutf8（在缺少中文时也安全）。
    同时尝试在有 xelatex 时切到 xeCJK 方案。
    """
    logger.info(f"为 {tex_file.name} 添加中文支持")

    content = tex_file.read_text(encoding='utf-8')
    original_content = content

    has_xelatex = _shutil.which('xelatex') is not None
    if has_xelatex:
        if get_config().latex_engine != 'xelatex':
            update_config(latex_engine='xelatex')
            logger.info("检测到 xelatex，已将编译引擎切换为 xelatex")
        if '\\usepackage{xeCJK}' not in content:
            lines = content.split('\n')
            insert_idx = None
            for i, line in enumerate(lines):
                if line.strip().startswith('\\usepackage'):
                    insert_idx = i
            if insert_idx is not None:
                lines.insert(insert_idx + 1, '\\usepackage{xeCJK}')
            else:
                for i, line in enumerate(lines):
                    if line.strip().startswith('\\documentclass'):
                        lines.insert(i + 1, '\\usepackage{xeCJK}')
                        break
            content = '\n'.join(lines)
            logger.debug("已添加 xeCJK 包")
    else:
        if '\\usepackage{CJKutf8}' not in content:
            lines = content.split('\n')
            last_package_idx = -1
            for i, line in enumerate(lines):
                if line.strip().startswith('\\usepackage'):
                    last_package_idx = i
            if last_package_idx >= 0:
                lines.insert(last_package_idx + 1, '\\usepackage{CJKutf8}')
            else:
                for i, line in enumerate(lines):
                    if line.strip().startswith('\\documentclass'):
                        lines.insert(i + 1, '\\usepackage{CJKutf8}')
                        break
            content = '\n'.join(lines)
            logger.debug("添加CJKutf8包")
        if '\\begin{CJK}' not in content:
            content = re.sub(
                r'(\\begin\{document\})',
                r'\\usepackage{CJKutf8}\n\\begin{document}\n\\begin{CJK}{UTF8}{gbsn}',
                content,
                count=1
            )
            content = re.sub(
                r'(\\end\{document\})',
                r'\\end{CJK}\n\\end{document}',
                content,
                count=1
            )
            logger.debug("添加CJK环境")

    if content != original_content:
        tex_file.write_text(content, encoding='utf-8')
        logger.info("中文支持注入完成")


def has_chinese_characters(content: str) -> bool:
    """检查内容是否包含中文字符"""
    for char in content:
        if 0x4e00 <= ord(char) <= 0x9fff:
            return True
    return False


def is_subpath(child: Path, parent: Path) -> bool:
    """判断 child 是否位于 parent 之下（基于规范化路径，比对 path.parts）。

    不依赖 try/except，相比通过 relative_to 捕获异常更轻量。
    """
    child_resolved = child.resolve()
    parent_resolved = parent.resolve()
    child_parts = child_resolved.parts
    parent_parts = parent_resolved.parts
    if len(child_parts) < len(parent_parts):
        return False
    return child_parts[: len(parent_parts)] == parent_parts


