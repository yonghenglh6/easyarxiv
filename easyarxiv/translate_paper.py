#!/usr/bin/env python3
"""
论文翻译脚本

使用方法：
python translate_paper.py <输入目录> [输出目录] [并发数]

功能：
1. 输入目录（如 2508.02324）
2. 创建输出目录（自定义或默认为 输入目录_translate）
3. 对tex文件进行中文翻译，保持格式和专业术语
4. 其他文件直接复制
"""

import os
import sys
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from translate_utils import translate_tex_content, should_translate_file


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


def process_directory(input_dir: str, output_dir: str = None, max_workers: int = 16):
    """处理输入目录"""
    input_path = Path(input_dir)
    
    if not input_path.exists():
        print(f"错误：输入目录 {input_dir} 不存在")
        return False
    
    if not input_path.is_dir():
        print(f"错误：{input_dir} 不是一个目录")
        return False
    
    # 创建输出目录
    if output_dir is None:
        output_dir = f"{input_dir}_translate"
    output_path = Path(output_dir)
    
    # # 如果输出目录存在，询问是否覆盖
    # if output_path.exists():
    #     response = input(f"输出目录 {output_dir} 已存在，是否覆盖？(y/n): ")
    #     if response.lower() != 'y':
    #         print("取消操作")
    #         return False
    #     shutil.rmtree(output_path)
    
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
            # if 'section_data' not in file:
            #     continue
            if os.path.exists(dst_file):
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


def main():
    """主函数"""
    if len(sys.argv) < 2 or len(sys.argv) > 4:
        print("使用方法：python translate_paper.py <输入目录> [输出目录] [并发数]")
        print("例如：python translate_paper.py 2508.02324")
        print("例如：python translate_paper.py 2508.02324 translated_output")
        print("例如：python translate_paper.py 2508.02324 translated_output 8")
        print("默认输出目录：输入目录_translate")
        print("默认并发数：16")
        sys.exit(1)
    
    input_dir = sys.argv[1]
    output_dir = None
    max_workers = 16
    
    if len(sys.argv) >= 3:
        # 判断第二个参数是数字（并发数）还是字符串（输出目录）
        try:
            max_workers = int(sys.argv[2])
            if max_workers < 1:
                print("错误：并发数必须大于0")
                sys.exit(1)
        except ValueError:
            # 不是数字，当作输出目录处理
            output_dir = sys.argv[2]
    
    if len(sys.argv) == 4:
        # 有三个参数：输入目录、输出目录、并发数
        try:
            max_workers = int(sys.argv[3])
            if max_workers < 1:
                print("错误：并发数必须大于0")
                sys.exit(1)
        except ValueError:
            print("错误：并发数必须是有效的整数")
            sys.exit(1)
    
    print(f"开始处理目录: {input_dir}")
    if output_dir:
        print(f"输出目录: {output_dir}")
    else:
        print(f"输出目录: {input_dir}_translate（默认）")
    print(f"最大并发数: {max_workers}")
    
    success = process_directory(input_dir, output_dir, max_workers)
    if success:
        print("翻译完成！")
    else:
        print("翻译失败！")
        sys.exit(1)


if __name__ == "__main__":
    main()
