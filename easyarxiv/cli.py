"""
EasyArxiv 命令行接口
"""

import argparse
import sys
from pathlib import Path

from .core import ArxivPipeline, LocalPipeline
from .downloader import download_paper_source
from .translator import translate_directory
from .compiler import compile_pdf_document


def main():
    """主命令行入口"""
    parser = argparse.ArgumentParser(
        description="EasyArxiv - 简单易用的 ArXiv 论文翻译和处理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  easyarxiv 2508.02324
  easyarxiv 2508.02324 --output 2508.02324.pdf
  easyarxiv 2508.02324 --output 2508.02324.pdf --workers 8
  easyarxiv 2508.02324 --download-dir ./papers --output-dir custom_dir
  easyarxiv 2508.02324 --no-cleanup --keep-source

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
    
    parser.add_argument(
        '--version', '-v',
        action='version',
        version='%(prog)s 0.1.0'
    )
    
    args = parser.parse_args()
    
    # 创建并运行流水线
    pipeline = ArxivPipeline(
        download_dir=args.download_dir,
        workers=args.workers,
        force=args.force,
        keep_source=args.keep_source,
        cleanup=not args.no_cleanup
    )
    
    try:
        result = pipeline.process(
            arxiv_id=args.arxiv_id,
            output_pdf=args.output_pdf,
            output_dir=args.output_dir
        )
        
        if result['success']:
            print(f"\n🎉 成功处理论文 {args.arxiv_id}")
            print(f"PDF 文件: {result['pdf_path']}")
            sys.exit(0)
        else:
            print(f"\n❌ 处理论文 {args.arxiv_id} 失败: {result['error']}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"\n程序出错: {e}")
        sys.exit(1)


def download_main():
    """下载命令入口"""
    parser = argparse.ArgumentParser(
        description="下载 ArXiv 论文源码"
    )
    
    parser.add_argument('arxiv_id', help='ArXiv 论文ID')
    parser.add_argument('--output-dir', default='./downloads', help='输出目录')
    
    args = parser.parse_args()
    
    try:
        result = download_paper_source(args.arxiv_id, args.output_dir)
        print(f"✅ 下载完成: {result['src_path']}")
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        sys.exit(1)


def translate_main():
    """翻译命令入口"""
    parser = argparse.ArgumentParser(
        description="翻译 LaTeX 目录"
    )
    
    parser.add_argument('input_dir', help='输入目录')
    parser.add_argument('--output-dir', help='输出目录')
    parser.add_argument('--workers', type=int, default=16, help='并发数')
    
    args = parser.parse_args()
    
    output_dir = args.output_dir or f"{args.input_dir}_translated"
    
    try:
        success = translate_directory(args.input_dir, output_dir, args.workers)
        if success:
            print(f"✅ 翻译完成: {output_dir}")
        else:
            print("❌ 翻译失败")
            sys.exit(1)
    except Exception as e:
        print(f"❌ 翻译失败: {e}")
        sys.exit(1)


def compile_main():
    """编译命令入口"""
    parser = argparse.ArgumentParser(
        description="编译 LaTeX 文档"
    )
    
    parser.add_argument('tex_file', help='LaTeX 文件路径')
    parser.add_argument('--output', help='输出PDF文件名')
    
    args = parser.parse_args()
    
    try:
        pdf_path = compile_pdf_document(Path(args.tex_file), args.output)
        print(f"✅ 编译完成: {pdf_path}")
    except Exception as e:
        print(f"❌ 编译失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
