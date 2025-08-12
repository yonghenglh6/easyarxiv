"""
工具函数模块
"""

import os
import re
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional


def find_main_tex_file(directory: str) -> Optional[Path]:
    """在目录中查找主要的tex文件"""
    tex_files = list(Path(directory).glob("*.tex"))
    
    # 优先查找包含 \documentclass 的文件
    for tex_file in tex_files:
        try:
            with open(tex_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if '\\documentclass' in content:
                    return tex_file
        except:
            continue
    
    # 如果没找到，返回第一个tex文件
    return tex_files[0] if tex_files else None


def cleanup_temp_files(tex_dir: Path):
    """清理临时文件"""
    print("\n" + "="*60)
    print("步骤 5: 清理临时文件")
    print("="*60)
    
    temp_extensions = ['.aux', '.log', '.out', '.bbl', '.blg', '.toc', '.lof', '.lot']
    
    for ext in temp_extensions:
        temp_files = list(tex_dir.glob(f"*{ext}"))
        for temp_file in temp_files:
            try:
                temp_file.unlink()
                print(f"删除临时文件: {temp_file.name}")
            except Exception as e:
                print(f"删除 {temp_file.name} 失败: {e}")


def backup_file(file_path: str) -> bool:
    """创建文件备份"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{file_path}.backup_{timestamp}"
    
    try:
        with open(file_path, 'r', encoding='utf-8') as original:
            content = original.read()
        
        with open(backup_path, 'w', encoding='utf-8') as backup:
            backup.write(content)
        
        print(f"✓ 已创建备份文件: {backup_path}")
        return True
    except Exception as e:
        print(f"✗ 创建备份失败: {e}")
        return False


def check_cjk_package(content: str) -> bool:
    """检查是否已包含CJKutf8包"""
    pattern = r'\\usepackage\{CJKutf8\}'
    return bool(re.search(pattern, content))


def check_cjk_environment(content: str) -> bool:
    """检查是否已包含CJK环境"""
    begin_pattern = r'\\begin\{CJK\}'
    end_pattern = r'\\end\{CJK\}'
    return bool(re.search(begin_pattern, content)) and bool(re.search(end_pattern, content))


def add_cjk_package(content: str) -> str:
    """添加CJKutf8包"""
    # 查找其他usepackage命令的位置
    usepackage_pattern = r'\\usepackage\{[^}]+\}'
    matches = list(re.finditer(usepackage_pattern, content))
    
    if matches:
        # 在最后一个usepackage后添加
        last_match = matches[-1]
        insert_pos = last_match.end()
        cjk_package = '\n\\usepackage{CJKutf8}'
        content = content[:insert_pos] + cjk_package + content[insert_pos:]
        print("✓ 已添加 \\usepackage{CJKutf8}")
    else:
        # 如果没找到usepackage，在documentclass后添加
        documentclass_pattern = r'\\documentclass\{[^}]+\}'
        match = re.search(documentclass_pattern, content)
        if match:
            insert_pos = match.end()
            cjk_package = '\n\\usepackage{CJKutf8}'
            content = content[:insert_pos] + cjk_package + content[insert_pos:]
            print("✓ 已添加 \\usepackage{CJKutf8}")
        else:
            print("✗ 警告: 未找到合适位置添加CJKutf8包")
    
    return content


def add_cjk_environment(content: str) -> str:
    """添加CJK环境"""
    # 在\\begin{document}后添加\\begin{CJK}{UTF8}{gbsn}
    begin_doc_pattern = r'(\\begin\{document\})'
    if re.search(begin_doc_pattern, content):
        content = re.sub(
            begin_doc_pattern,
            r'\1\n\\begin{CJK}{UTF8}{gbsn}',
            content
        )
        print("✓ 已添加 \\begin{CJK}{UTF8}{gbsn}")
    else:
        print("✗ 警告: 未找到 \\begin{document}")
        return content
    
    # 在\\end{document}前添加\\end{CJK}
    end_doc_pattern = r'(\\end\{document\})'
    if re.search(end_doc_pattern, content):
        content = re.sub(
            end_doc_pattern,
            r'\\end{CJK}\n\1',
            content
        )
        print("✓ 已添加 \\end{CJK}")
    else:
        print("✗ 警告: 未找到 \\end{document}")
    
    return content


def has_chinese_characters(content: str) -> bool:
    """检查内容是否包含中文字符"""
    # 使用Unicode范围检测中文字符
    chinese_chars = []
    for char in content:
        if ord(char) >= 0x4e00 and ord(char) <= 0x9fff:
            chinese_chars.append(char)
    return len(chinese_chars) > 0


def add_cjk_support(tex_file_path: Path, output_path: Optional[Path] = None, force: bool = False) -> bool:
    """
    为LaTeX文件添加CJK支持
    
    Args:
        tex_file_path: LaTeX文件路径
        output_path: 输出文件路径（可选，默认覆盖原文件）
        force: 强制处理
        
    Returns:
        是否成功
    """
    print("\n" + "="*60)
    print("步骤 3: 添加中文支持")
    print("="*60)
    
    # 检查文件是否存在
    if not tex_file_path.exists():
        print(f"✗ 错误: 文件不存在 - {tex_file_path}")
        return False
    
    # 如果没有指定输出路径，则覆盖原文件
    if output_path is None:
        output_path = tex_file_path
        overwrite_original = True
    else:
        overwrite_original = False
    
    try:
        # 读取文件内容
        with open(tex_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"📄 处理文件: {tex_file_path}")
        
        # 检查是否包含中文字符
        if not has_chinese_characters(content):
            print("ℹ  文件中未检测到中文字符")
            if not force:
                print("跳过CJK支持添加")
                return True
        else:
            print("✓ 检测到中文字符")
        
        # 检查是否已经有CJK支持
        has_package = check_cjk_package(content)
        has_environment = check_cjk_environment(content)
        
        if has_package and has_environment:
            print("ℹ  文件已包含完整的CJK支持，无需修改")
            if not overwrite_original:
                # 如果输出到新文件，即使不需要修改也要复制
                shutil.copy2(tex_file_path, output_path)
                print(f"✓ 文件已复制到: {output_path}")
            return True
        
        # 仅在覆盖原文件时创建备份
        if overwrite_original and not backup_file(str(tex_file_path)):
            return False
        
        # 添加缺失的CJK支持
        if not has_package:
            content = add_cjk_package(content)
        else:
            print("ℹ  已存在 \\usepackage{CJKutf8}")
        
        if not has_environment:
            content = add_cjk_environment(content)
        else:
            print("ℹ  已存在CJK环境")
        
        # 写入修改后的内容
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        if overwrite_original:
            print(f"✅ 成功添加CJK支持到 {tex_file_path}")
        else:
            print(f"✅ 成功添加CJK支持，输出到 {output_path}")
        return True
        
    except Exception as e:
        print(f"✗ 处理文件时出错: {e}")
        return False
