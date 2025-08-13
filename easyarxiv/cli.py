"""
EasyArxiv 命令行接口
"""

import sys
import argparse
import logging
from typing import Optional

from .config import get_config, update_config
from .utils import setup_logging
from .core import EasyArxivProcessor
from .exceptions import EasyArxivError


def create_parser() -> argparse.ArgumentParser:
    """创建命令行解析器"""
    parser = argparse.ArgumentParser(
        prog="easyarxiv",
        description="EasyArxiv - 极简ArXiv论文翻译工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  easyarxiv 2308.02324                    # 处理ArXiv论文
  easyarxiv 2308.02324 -o paper.pdf      # 指定输出文件名
  easyarxiv -l ./paper_dir                # 处理本地目录
  easyarxiv 2308.02324 -w 8              # 设置并发数
  easyarxiv 2308.02324 -v                # 详细输出
        """
    )
    
    # 位置参数
    parser.add_argument('arxiv_id', nargs='?', help='ArXiv 论文ID (如 2308.02324)')
    
    # 可选参数
    parser.add_argument('-l', '--local', help='本地LaTeX目录路径')
    parser.add_argument('-o', '--output', help='输出PDF文件名')
    parser.add_argument('-w', '--workers', type=int, default=16, help='并发线程数 (默认: 16)')
    parser.add_argument('-d', '--download-dir', default='./outputs', help='输出根目录 (默认: ./outputs)')
    parser.add_argument('--no-cleanup', action='store_true', help='不清理临时文件')
    parser.add_argument('--keep-source', action='store_true', help='保留下载的源码')
    parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')
    
    return parser


def validate_args(args) -> None:
    """验证命令行参数"""
    if not args.arxiv_id and not args.local:
        raise ValueError("必须提供ArXiv ID或本地目录路径")
    
    if args.arxiv_id and args.local:
        raise ValueError("不能同时提供ArXiv ID和本地目录路径")


def setup_config(args) -> None:
    """根据命令行参数设置配置"""
    config_updates = {
        'workers': args.workers,
        'download_dir': args.download_dir,
        'base_output_dir': args.download_dir,
        'cleanup_temp_files': not args.no_cleanup,
        'keep_source': args.keep_source,
        'log_level': logging.DEBUG if args.verbose else logging.INFO
    }
    
    update_config(**config_updates)


def main() -> int:
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args()
    
    try:
        # 验证参数
        validate_args(args)
        
        # 设置配置
        setup_config(args)
        
        # 设置日志
        setup_logging()
        
        # 创建处理器
        processor = EasyArxivProcessor()
        
        # 执行处理
        if args.arxiv_id:
            result = processor.process_arxiv(args.arxiv_id, args.output)
        else:
            result = processor.process_local(args.local, args.output)
        
        # 处理结果
        if result['success']:
            print(f"✅ 处理完成！PDF文件: {result['pdf_path']}")
            return 0
        else:
            print(f"❌ 处理失败: {result.get('error', '未知错误')}")
            return 1
    
    except KeyboardInterrupt:
        print("\n用户中断")
        return 1
    except (ValueError, EasyArxivError) as e:
        print(f"❌ 参数错误: {e}")
        return 1
    except Exception as e:
        print(f"❌ 程序出错: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

