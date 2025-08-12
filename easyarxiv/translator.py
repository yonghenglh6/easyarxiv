"""
LaTeX 翻译器模块
"""

import os
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# 从原有文件导入翻译功能
import sys
import importlib.util

def _load_translate_utils():
    """动态加载翻译工具"""
    # 尝试从当前包目录加载
    current_dir = Path(__file__).parent
    translate_utils_path = current_dir / "translate_utils.py"
    
    if translate_utils_path.exists():
        spec = importlib.util.spec_from_file_location("translate_utils", translate_utils_path)
        translate_utils = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(translate_utils)
        return translate_utils
    else:
        # 如果找不到，尝试直接导入（开发环境）
        try:
            import translate_utils
            return translate_utils
        except ImportError:
            raise ImportError("无法找到 translate_utils 模块")

# 加载翻译工具
translate_utils = _load_translate_utils()
translate_tex_content = translate_utils.translate_tex_content
should_translate_file = translate_utils.should_translate_file


def copy_file(src_file: Path, dst_file: Path):
    """复制文件到目标位置"""
    # 确保目标目录存在
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_file, dst_file)
    print(f"复制文件: {src_file} -> {dst_file}")


def translate_tex_file_worker(args):
    """翻译单个tex文件的工作函数，用于并行处理"""
    src_file, dst_file = args
    try:
        print(f"开始翻译: {src_file.name}")
        
        # 读取原文件
        with open(src_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 确保目标目录存在
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 翻译内容
        translated_content = translate_tex_content(content, debug=True)
        
        # 写入目标文件
        with open(dst_file, 'w', encoding='utf-8') as f:
            f.write(translated_content)
        
        print(f"完成翻译: {src_file.name}")
        return src_file, dst_file, True, None
        
    except Exception as e:
        error_msg = f"翻译文件 {src_file} 时出错：{e}"
        print(error_msg)
        # 如果翻译失败，则复制原文件
        try:
            copy_file(src_file, dst_file)
            return src_file, dst_file, False, error_msg
        except Exception as copy_error:
            return src_file, dst_file, False, f"{error_msg}; 复制也失败: {copy_error}"


def translate_directory(input_dir: str, output_dir: str, max_workers: int = 16) -> bool:
    """
    翻译整个目录
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录 
        max_workers: 最大并发数
        
    Returns:
        是否成功
    """
    print("\n" + "="*60)
    print("步骤 2: 翻译论文")
    print("="*60)
    
    input_path = Path(input_dir)
    
    if not input_path.exists():
        print(f"错误：输入目录 {input_dir} 不存在")
        return False
    
    if not input_path.is_dir():
        print(f"错误：{input_dir} 不是一个目录")
        return False
    
    # 创建输出目录
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    print(f"创建输出目录: {output_dir}")
    
    # 收集所有文件信息
    tex_file_tasks = []  # 需要翻译的tex文件
    other_files = []     # 需要复制的其他文件
    
    for root, dirs, files in os.walk(input_path):
        for file in files:
            src_file = Path(root) / file
            # 计算相对路径
            rel_path = src_file.relative_to(input_path)
            dst_file = output_path / rel_path
            
            if dst_file.exists():
                continue
            
            if should_translate_file(file):
                tex_file_tasks.append((src_file, dst_file))
            else:
                other_files.append((src_file, dst_file))
    
    total_files = len(tex_file_tasks) + len(other_files)
    tex_files_count = len(tex_file_tasks)
    other_files_count = len(other_files)
    
    print(f"发现 {tex_files_count} 个tex文件需要翻译，{other_files_count} 个其他文件需要复制")
    
    # 先复制其他文件
    print("\n复制其他文件...")
    for src_file, dst_file in other_files:
        copy_file(src_file, dst_file)
    
    # 并行翻译所有tex文件
    if tex_file_tasks:
        print(f"\n开始并行翻译 {tex_files_count} 个tex文件，最大并发数: {max_workers}")
        
        translation_errors = []
        successful_translations = 0
        failed_translations = 0
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有翻译任务
            future_to_file = {
                executor.submit(translate_tex_file_worker, task): task 
                for task in tex_file_tasks
            }
            
            # 收集结果
            for future in as_completed(future_to_file):
                src_file, dst_file, success, error = future.result()
                
                if success:
                    successful_translations += 1
                else:
                    failed_translations += 1
                    translation_errors.append(error)
        
        print(f"\n翻译结果:")
        print(f"成功翻译: {successful_translations} 个文件")
        print(f"翻译失败: {failed_translations} 个文件")
        
        if translation_errors:
            print("\n翻译错误详情:")
            for error in translation_errors:
                print(f"  - {error}")
    
    print(f"\n处理完成!")
    print(f"总文件数: {total_files}")
    print(f"tex文件: {tex_files_count}")
    print(f"其他文件: {other_files_count}")
    print(f"输出目录: {output_dir}")
    
    return True
