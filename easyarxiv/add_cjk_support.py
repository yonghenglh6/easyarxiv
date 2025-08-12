#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LaTeX中文支持脚本
自动在LaTeX文件中添加CJK支持，使其能够正确编译包含中文字符的文档

用法：
    python add_cjk_support.py <tex_file_path> [output_file_path]
    
功能：
    1. 检查文件是否已经包含CJKutf8包
    2. 如果没有，添加\\usepackage{CJKutf8}
    3. 在\\begin{document}后添加\\begin{CJK}{UTF8}{gbsn}
    4. 在\\end{document}前添加\\end{CJK}
    5. 可选择输出到新文件或覆盖原文件
    6. 创建备份文件（仅在覆盖原文件时）
"""

import sys
import os
import re
import shutil
import argparse
from datetime import datetime


def backup_file(file_path):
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


def check_cjk_package(content):
    """检查是否已包含CJKutf8包"""
    pattern = r'\\usepackage\{CJKutf8\}'
    return bool(re.search(pattern, content))


def check_cjk_environment(content):
    """检查是否已包含CJK环境"""
    begin_pattern = r'\\begin\{CJK\}'
    end_pattern = r'\\end\{CJK\}'
    return bool(re.search(begin_pattern, content)) and bool(re.search(end_pattern, content))


def add_cjk_package(content):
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


def add_cjk_environment(content):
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


def has_chinese_characters(content):
    """检查内容是否包含中文字符"""
    # 使用Unicode范围检测中文字符
    chinese_chars = []
    for char in content:
        if ord(char) >= 0x4e00 and ord(char) <= 0x9fff:
            chinese_chars.append(char)
    return len(chinese_chars) > 0


def process_tex_file(file_path, output_path=None, force=False):
    """处理LaTeX文件，添加CJK支持"""
    
    # 检查文件是否存在
    if not os.path.exists(file_path):
        print(f"✗ 错误: 文件不存在 - {file_path}")
        return False
    
    # 如果没有指定输出路径，则覆盖原文件
    if output_path is None:
        output_path = file_path
        overwrite_original = True
    else:
        overwrite_original = False
    
    # 检查文件扩展名
    if not file_path.lower().endswith('.tex'):
        print(f"✗ 警告: 文件可能不是LaTeX文件 - {file_path}")
        if not force:
            response = input("是否继续处理? (y/N): ")
            if response.lower() != 'y':
                return False
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"📄 处理文件: {file_path}")
        
        # 检查是否包含中文字符
        if not has_chinese_characters(content):
            print("ℹ  文件中未检测到中文字符")
            if not force:
                response = input("是否仍要添加CJK支持? (y/N): ")
                if response.lower() != 'y':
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
                shutil.copy2(file_path, output_path)
                print(f"✓ 文件已复制到: {output_path}")
            return True
        
        # 仅在覆盖原文件时创建备份
        if overwrite_original and not backup_file(file_path):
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
            print(f"✅ 成功添加CJK支持到 {file_path}")
        else:
            print(f"✅ 成功添加CJK支持，输出到 {output_path}")
        return True
        
    except Exception as e:
        print(f"✗ 处理文件时出错: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="为LaTeX文件自动添加CJK中文支持",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python add_cjk_support.py document.tex
  python add_cjk_support.py document.tex output.tex
  python add_cjk_support.py /path/to/paper.tex /path/to/output.tex --force
  
注意:
  - 脚本会自动创建备份文件
  - 如果文件已包含CJK支持则跳过
  - 使用 --force 跳过所有确认提示
        """
    )
    
    parser.add_argument(
        'tex_file',
        help='要处理的LaTeX文件路径'
    )
    
    parser.add_argument(
        'output_file',
        nargs='?',
        help='输出文件路径（可选，默认覆盖原文件）'
    )
    
    parser.add_argument(
        '--force', '-f',
        action='store_true',
        help='强制处理，跳过所有确认提示'
    )
    
    args = parser.parse_args()
    
    # 转换为绝对路径
    tex_file = os.path.abspath(args.tex_file)
    output_file = os.path.abspath(args.output_file) if args.output_file else None
    
    print("=" * 50)
    print("LaTeX CJK中文支持添加工具")
    print("=" * 50)
    
    success = process_tex_file(tex_file, output_file, args.force)
    
    if success:
        print("\n🎉 处理完成！现在可以使用以下命令编译:")
        print(f"cd {os.path.dirname(tex_file)}")
        print(f"pdflatex -interaction=nonstopmode {os.path.basename(tex_file)}")
    else:
        print("\n❌ 处理失败")
        sys.exit(1)


if __name__ == "__main__":
    main()