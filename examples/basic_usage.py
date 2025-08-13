#!/usr/bin/env python3
"""
EasyArxiv 基本使用示例
"""

from easyarxiv import ArxivPipeline, LocalPipeline


def example_arxiv_pipeline():
    """ArXiv 流水线示例"""
    print("=" * 60)
    print("ArXiv 流水线示例")
    print("=" * 60)
    
    # 创建流水线实例
    pipeline = ArxivPipeline(
        download_dir="./downloads",
        workers=8,
        force=True,
        keep_source=False,
        cleanup=True
    )
    
    # 处理论文
    arxiv_id = "2308.02324"  # 替换为您想要的 ArXiv ID
    
    try:
        result = pipeline.process(
            arxiv_id=arxiv_id,
            output_pdf=f"{arxiv_id}_chinese.pdf"
        )
        
        if result['success']:
            print(f"✅ 成功处理论文 {arxiv_id}")
            print(f"PDF 文件: {result['pdf_path']}")
            print(f"翻译目录: {result['translated_dir']}")
        else:
            print(f"❌ 处理失败: {result['error']}")
            
    except Exception as e:
        print(f"❌ 程序出错: {e}")


def example_local_pipeline():
    """本地文件流水线示例"""
    print("\n" + "=" * 60)
    print("本地文件流水线示例")
    print("=" * 60)
    
    # 创建本地流水线实例
    pipeline = LocalPipeline(
        workers=4,
        force=True,
        cleanup=True
    )
    
    # 处理本地目录（需要先有本地 LaTeX 文件）
    input_dir = "./my_paper"  # 替换为您的本地目录
    
    try:
        result = pipeline.process(
            input_dir=input_dir,
            output_pdf="my_chinese_paper.pdf",
            output_dir="./translated_paper"
        )
        
        if result['success']:
            print(f"✅ 成功处理目录 {input_dir}")
            print(f"PDF 文件: {result['pdf_path']}")
            print(f"翻译目录: {result['translated_dir']}")
        else:
            print(f"❌ 处理失败: {result['error']}")
            
    except Exception as e:
        print(f"❌ 程序出错: {e}")


def example_step_by_step():
    """分步处理示例"""
    print("\n" + "=" * 60)
    print("分步处理示例")
    print("=" * 60)
    
    from easyarxiv import download_paper_source, translate_directory, compile_pdf_document
    from easyarxiv.utils import find_main_tex_file, add_cjk_support
    
    arxiv_id = "2308.02324"
    
    try:
        # 步骤1: 下载
        print("步骤1: 下载论文...")
        download_info = download_paper_source(arxiv_id, "./downloads")
        source_dir = download_info['src_path']
        print(f"下载完成: {source_dir}")
        
        # 步骤2: 翻译
        print("\n步骤2: 翻译论文...")
        output_dir = f"./{arxiv_id}_translated_manual"
        translate_directory(source_dir, output_dir, workers=4)
        print(f"翻译完成: {output_dir}")
        
        # 步骤3: 添加中文支持
        print("\n步骤3: 添加中文支持...")
        main_tex = find_main_tex_file(output_dir)
        if main_tex:
            add_cjk_support(main_tex, force=True)
            print(f"中文支持添加完成: {main_tex}")
        else:
            print("未找到主要 tex 文件")
            return
        
        # 步骤4: 编译PDF
        print("\n步骤4: 编译PDF...")
        pdf_path = compile_pdf_document(main_tex, f"{arxiv_id}_manual.pdf")
        print(f"编译完成: {pdf_path}")
        
    except Exception as e:
        print(f"❌ 处理失败: {e}")


if __name__ == "__main__":
    # 运行 ArXiv 流水线示例
    example_arxiv_pipeline()
    
    # 运行本地文件流水线示例（如果有本地文件）
    # example_local_pipeline()
    
    # 运行分步处理示例
    # example_step_by_step()

