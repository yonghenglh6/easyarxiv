#!/usr/bin/env python3
"""
ArXiv 论文完整流水线脚本

功能：
1. 从 ArXiv 下载论文源码
2. 解压源码文件
3. 翻译 LaTeX 文件
4. 添加中文支持
5. 编译生成 PDF
6. 自动清理临时文件
"""

import os
import sys
import subprocess
import shutil
import glob
import argparse
import requests
import tarfile
from pathlib import Path
from typing import Dict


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


def check_venv_and_activate():
    """检查并激活.venv虚拟环境"""
    venv_path = Path(".venv")
    if venv_path.exists():
        print("发现 .venv 虚拟环境")
        if os.name == 'nt':  # Windows
            activate_script = venv_path / "Scripts" / "activate.bat"
            python_executable = venv_path / "Scripts" / "python.exe"
        else:  # Unix/Linux/macOS
            activate_script = venv_path / "bin" / "activate"
            python_executable = venv_path / "bin" / "python"
        
        if python_executable.exists():
            print(f"使用虚拟环境中的Python: {python_executable}")
            return str(python_executable)
    
    print("使用系统Python")
    return sys.executable


def download_paper_source(paper_id: str, output_dir: str = './downloads') -> Dict:
    """
    从https://arxiv.org/src/{paper_id}下载论文源码, 下载的文件其实是tar.gz格式，解压到目标目录，返回解压后的信息
    Args:
        paper_id: 论文ID
        output_dir: 输出目录
    Returns:
        Dict: 包含下载信息的字典
    """
    print("\n" + "="*60)
    print("步骤 1: 下载 ArXiv 论文源码")
    print("="*60)
    
    # 创建输出目录
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # 构建下载URL
    url = f'https://arxiv.org/src/{paper_id}'
    print(f"正在下载论文源码: {url}")
    
    try:
        # 下载tar.gz文件
        response = requests.get(url)
        if response.status_code != 200:
            raise Exception(f"Failed to download paper source {paper_id}, status code: {response.status_code}")
        
        # 保存tar.gz文件
        tar_path = os.path.join(output_dir, f'{paper_id}.tar.gz')
        with open(tar_path, 'wb') as f:
            f.write(response.content)
        
        print(f"下载完成: {tar_path} ({len(response.content)} bytes)")
        
        # 创建解压目录
        extract_dir = os.path.join(output_dir, paper_id)
        if os.path.exists(extract_dir):
            print(f"清理已存在的目录: {extract_dir}")
            shutil.rmtree(extract_dir)
        os.makedirs(extract_dir)
        
        # 解压tar.gz文件
        try:
            with tarfile.open(tar_path, 'r:gz') as tar:
                tar.extractall(path=extract_dir)
            print(f"成功解压到: {extract_dir}")
        except Exception as e:
            raise Exception(f"Failed to extract tar.gz file: {str(e)}")
        
        # 获取解压后的文件列表
        extracted_files = []
        for root, dirs, files in os.walk(extract_dir):
            for file in files:
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, extract_dir)
                extracted_files.append(relative_path)
        
        # 计算总文件大小
        total_size = 0
        for root, dirs, files in os.walk(extract_dir):
            for file in files:
                file_path = os.path.join(root, file)
                total_size += os.path.getsize(file_path)
        
        # 返回信息字典
        result = {
            'paper_id': paper_id,
            'src_path': extract_dir,
            'tar_path': tar_path,
            'tar_size': os.path.getsize(tar_path),
            'total_extracted_size': total_size,
            'extracted_files': extracted_files,
            'file_count': len(extracted_files)
        }
        
        print(f"解压完成: {len(extracted_files)} 个文件, 总大小: {total_size} bytes")
        
        # 删除tar.gz文件（节省空间）
        if os.path.exists(tar_path):
            os.remove(tar_path)
            print(f"已删除压缩文件: {tar_path}")
        
        return result
        
    except Exception as e:
        print(f"下载或解压失败: {e}")
        raise


def translate_paper(input_dir, output_dir, max_workers, python_executable):
    """步骤2: 翻译论文"""
    print("\n" + "="*60)
    print("步骤 2: 翻译论文")
    print("="*60)
    
    cmd = [python_executable, "translate_paper.py", input_dir, output_dir, str(max_workers)]
    return run_command(cmd)


def find_main_tex_file(directory):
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


def add_cjk_support(tex_file_path, python_executable, force=False):
    """步骤3: 添加中文支持"""
    print("\n" + "="*60)
    print("步骤 3: 添加中文支持")
    print("="*60)
    
    cmd = [python_executable, "add_cjk_support.py", str(tex_file_path)]
    if force:
        cmd.append("--force")
    return run_command(cmd)


def compile_pdf(tex_file_path, output_pdf_name):
    """步骤4: 编译PDF"""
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
        print("❌ 未找到任何PDF文件，编译失败")
        return False
    
    # 重命名PDF文件
    if output_pdf_name:
        target_pdf = Path(output_pdf_name)
        if not target_pdf.is_absolute():
            target_pdf = Path.cwd() / target_pdf
        
        try:
            shutil.move(str(generated_pdf), str(target_pdf))
            print(f"PDF已保存为: {target_pdf}")
        except Exception as e:
            print(f"移动PDF文件时出错: {e}")
            print(f"PDF仍位于: {generated_pdf}")
    else:
        print(f"PDF生成完成: {generated_pdf}")
    
    return True


def cleanup_temp_files(tex_dir):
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


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="ArXiv 论文完整流水线脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python arxiv_pipeline.py 2508.02324
  python arxiv_pipeline.py 2508.02324 --output 2508.02324.pdf
  python arxiv_pipeline.py 2508.02324 --output 2508.02324.pdf --workers 8
  python arxiv_pipeline.py 2508.02324 --download-dir ./papers --output-dir custom_dir
  python arxiv_pipeline.py 2508.02324 --no-cleanup --keep-source

功能:
  1. 从 ArXiv 下载论文源码
  2. 解压源码文件  
  3. 翻译 LaTeX 文件
  4. 添加中文支持
  5. 编译生成 PDF
  6. 自动清理临时文件
        """
    )
    
    parser.add_argument(
        'arxiv_id',
        help='ArXiv 论文ID（如：2508.02324）'
    )
    
    parser.add_argument(
        '--output', '-o',
        dest='output_pdf',
        help='输出PDF文件名（默认使用ArXiv ID）'
    )
    
    parser.add_argument(
        '--download-dir',
        default='./downloads',
        help='下载文件的存储目录（默认: ./downloads）'
    )
    
    parser.add_argument(
        '--output-dir', '-d',
        dest='output_dir',
        help='翻译文件的输出目录（默认为ArXiv ID_translated）'
    )
    
    parser.add_argument(
        '--workers', '-w',
        type=int,
        default=16,
        help='翻译时的并发线程数（默认: 16）'
    )
    
    parser.add_argument(
        '--no-cleanup',
        action='store_true',
        help='不清理编译过程中的临时文件'
    )
    
    parser.add_argument(
        '--keep-source',
        action='store_true',
        help='保留下载的源码目录'
    )
    
    parser.add_argument(
        '--force', '-f',
        action='store_true',
        help='强制处理，跳过所有确认提示'
    )
    
    return parser.parse_args()


def main():
    """主函数"""
    args = parse_args()
    
    arxiv_id = args.arxiv_id
    download_dir = args.download_dir
    output_pdf_name = args.output_pdf or f"{arxiv_id}.pdf"
    max_workers = args.workers
    
    # 生成输出目录名
    if args.output_dir:
        output_dir = args.output_dir
    else:
        output_dir = f"{arxiv_id}_translated"
    
    print("="*60)
    print("ArXiv 论文完整流水线")
    print("="*60)
    print(f"ArXiv ID: {arxiv_id}")
    print(f"下载目录: {download_dir}")
    print(f"翻译输出目录: {output_dir}")
    print(f"输出PDF: {output_pdf_name}")
    print(f"并发数: {max_workers}")
    
    # 检查并激活虚拟环境
    python_executable = check_venv_and_activate()
    
    try:
        # 步骤1: 下载和解压论文源码
        download_info = download_paper_source(arxiv_id, download_dir)
        source_dir = download_info['src_path']
        
        # 步骤2: 翻译论文
        if not translate_paper(source_dir, output_dir, max_workers, python_executable):
            print("翻译失败，流水线终止")
            sys.exit(1)
        
        # 查找主要的tex文件
        main_tex_file = find_main_tex_file(output_dir)
        if not main_tex_file:
            print(f"在输出目录 {output_dir} 中未找到tex文件")
            sys.exit(1)
        
        print(f"找到主要tex文件: {main_tex_file}")
        
        # 步骤3: 添加中文支持
        if not add_cjk_support(main_tex_file, python_executable, args.force):
            print("添加中文支持失败，流水线终止")
            sys.exit(1)
        
        # 步骤4: 编译PDF
        if not compile_pdf(main_tex_file, output_pdf_name):
            print("PDF编译失败，流水线终止")
            sys.exit(1)
        
        # 步骤5: 清理临时文件
        if not args.no_cleanup:
            cleanup_temp_files(main_tex_file.parent)
        else:
            print("\n跳过临时文件清理")
        
        # 清理下载的源码目录（可选）
        if not args.keep_source and os.path.exists(source_dir):
            print(f"\n清理源码目录: {source_dir}")
            shutil.rmtree(source_dir)
        
        print("\n" + "="*60)
        print("🎉 完整流水线执行完成！")
        print("="*60)
        print(f"✅ ArXiv 论文 {arxiv_id} 处理完成")
        print(f"✅ 生成的PDF: {output_pdf_name}")
        
    except KeyboardInterrupt:
        print("\n用户中断了流水线执行")
        sys.exit(1)
    except Exception as e:
        print(f"\n流水线执行出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
