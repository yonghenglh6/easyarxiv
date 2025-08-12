"""
LaTeX 编译器模块
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import Optional


def run_command(cmd, cwd=None, check=True):
    """运行命令并输出结果"""
    print(f"执行命令: {' '.join(cmd)}")
    try:
        result = subprocess.run(
            cmd, 
            cwd=cwd, 
            check=check, 
            capture_output=True, 
            text=True,
            encoding='utf-8',
            errors='replace'  # 遇到编码错误时用替换字符代替
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print("警告/错误:", result.stderr)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"命令执行失败: {e}")
        if e.stdout:
            print("标准输出:", e.stdout)
        if e.stderr:
            print("错误输出:", e.stderr)
        return False
    except Exception as e:
        print(f"运行命令时出错: {e}")
        return False


def compile_pdf_document(tex_file_path: Path, output_pdf_name: Optional[str] = None) -> str:
    """
    编译 LaTeX 文档为 PDF
    
    Args:
        tex_file_path: LaTeX 文件路径
        output_pdf_name: 输出PDF文件名
        
    Returns:
        生成的PDF文件路径
    """
    print("\n" + "="*60)
    print("步骤 4: 编译PDF")
    print("="*60)
    
    tex_dir = tex_file_path.parent
    tex_filename = tex_file_path.name
    
    # 记录编译前的PDF文件
    pdf_files_before = set(tex_dir.glob("*.pdf"))
    
    # 编译LaTeX文件
    cmd = ["pdflatex", "-interaction=nonstopmode", tex_filename]
    print(f"开始编译: {tex_filename}")
    
    try:
        success = run_command(cmd, cwd=tex_dir, check=False)
        print(f"编译命令执行完成，返回码检查: {'成功' if success else '有警告/错误'}")
    except Exception as e:
        print(f"编译过程中出现异常: {e}")
        # 即使有异常，也继续检查是否生成了PDF
    
    # 查找新生成的PDF文件
    pdf_files_after = set(tex_dir.glob("*.pdf"))
    new_pdf_files = pdf_files_after - pdf_files_before
    
    # 检查是否有PDF文件（新生成的或已存在的）
    if new_pdf_files:
        generated_pdf = list(new_pdf_files)[0]
        print(f"✅ 新生成PDF文件: {generated_pdf}")
    elif pdf_files_after:
        generated_pdf = list(pdf_files_after)[0]
        print(f"✅ 使用已存在的PDF文件: {generated_pdf}")
    else:
        raise Exception("未找到任何PDF文件，编译失败")
    
    # 重命名PDF文件
    if output_pdf_name:
        target_pdf = Path(output_pdf_name)
        if not target_pdf.is_absolute():
            target_pdf = Path.cwd() / target_pdf
        
        try:
            shutil.move(str(generated_pdf), str(target_pdf))
            print(f"PDF已保存为: {target_pdf}")
            return str(target_pdf)
        except Exception as e:
            print(f"移动PDF文件时出错: {e}")
            print(f"PDF仍位于: {generated_pdf}")
            return str(generated_pdf)
    else:
        print(f"PDF生成完成: {generated_pdf}")
        return str(generated_pdf)
