"""
EasyArxiv 命令行接口（基于 EasyArxivPaper 的子命令式 CLI）
"""

import sys
import argparse
import logging

from easyarxiv.config import update_config
from easyarxiv.exceptions import EasyArxivError


def create_parser() -> argparse.ArgumentParser:
    """创建命令行解析器（必须接子命令）"""
    parser = argparse.ArgumentParser(
        prog="easyarxiv",
        description="EasyArxiv - arXiv 论文下载/翻译/结构化/Markdown 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  easyarxiv ensure_assets 2308.02324 -d ./outputs
  easyarxiv original_pdf 2308.02324
  easyarxiv translate_to_cn 2308.02324 -o paper_cn.pdf
  easyarxiv to_markdown 2308.02324 --out merged.md
  easyarxiv parse_structure 2308.02324            # 默认启用 LLM
  easyarxiv parse_structure 2308.02324 --no-llm   # 关闭 LLM
        """
    )

    # 全局选项
    parser.add_argument('-w', '--workers', type=int, default=16, help='并发线程数 (默认: 16)')
    parser.add_argument('-d', '--download-dir', default='./outputs', help='输出/缓存根目录 (默认: ./outputs)')
    parser.add_argument('--no-cleanup', action='store_true', help='不清理临时文件')
    parser.add_argument('--keep-source', action='store_true', help='保留下载的源码')
    parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')

    subparsers = parser.add_subparsers(dest='command', required=True)

    # ensure_assets
    p_assets = subparsers.add_parser('ensure_assets', help='下载源码与原始 PDF 并缓存')
    p_assets.add_argument('arxiv_id', help='ArXiv 论文ID (如 2308.02324)')

    # original_pdf
    p_pdf = subparsers.add_parser('original_pdf', help='下载并输出原始 PDF 路径')
    p_pdf.add_argument('arxiv_id', help='ArXiv 论文ID')

    # translate_to_cn
    p_trans = subparsers.add_parser('translate_to_cn', help='翻译并编译中文 PDF')
    p_trans.add_argument('arxiv_id', help='ArXiv 论文ID')
    p_trans.add_argument('-o', '--output', help='输出PDF文件名（默认: {id}_cn.pdf）')

    # to_markdown
    p_md = subparsers.add_parser('to_markdown', help='整篇论文转换为 Markdown（递归合并）')
    p_md.add_argument('arxiv_id', help='ArXiv 论文ID')
    p_md.add_argument('--out', help='输出 Markdown 路径（默认: <outputs>/<id>/merged.md）')

    # parse_structure
    p_struct = subparsers.add_parser('parse_structure', help='精细结构化解析（可选 LLM）')
    p_struct.add_argument('arxiv_id', help='ArXiv 论文ID')
    p_struct.add_argument('--no-llm', action='store_true', help='关闭 LLM')

    return parser


def setup_config(args) -> None:
    """根据命令行参数设置配置"""
    update_config(
        workers=args.workers,
        download_dir=args.download_dir,
        base_output_dir=args.download_dir,
        cleanup_temp_files=not args.no_cleanup,
        keep_source=args.keep_source,
        log_level=logging.DEBUG if args.verbose else logging.INFO,
    )


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()
    try:
        setup_config(args)
        # Import from easyarxiv.cli to allow tests to patch these names
        from easyarxiv.cli import setup_logging as _setup_logging
        _setup_logging()

        arxiv_id = getattr(args, 'arxiv_id', None)
        if not arxiv_id:
            parser.error('必须提供 arXiv 论文ID')

        # Import from easyarxiv.cli to allow tests to patch the class
        from easyarxiv.cli import EasyArxivPaper as _EasyArxivPaper
        paper = _EasyArxivPaper(arxiv_id=arxiv_id, cache_dir=args.download_dir)

        if args.command == 'ensure_assets':
            paper.ensure_assets()
            print('✅ 资源已就绪')
            return 0

        if args.command == 'original_pdf':
            path = paper.get_original_pdf()
            print(str(path))
            return 0

        if args.command == 'translate_to_cn':
            pdf = paper.get_translated_pdf()
            # 如果指定了输出名且不同，复制一份（确保父目录存在）
            if args.output:
                from pathlib import Path
                target = Path(args.download_dir) / arxiv_id / (args.output)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(Path(pdf).read_bytes())
                print(str(target))
            else:
                print(str(pdf))
            return 0

        if args.command == 'to_markdown':
            from pathlib import Path
            out = Path(args.out) if args.out else None
            md = paper.to_markdown(output_path=out)
            print(str(md))
            return 0

        if args.command == 'parse_structure':
            use_llm = not args.no_llm
            struct = paper.parse_structure_fine(use_llm=use_llm)
            import json
            print(json.dumps(struct, ensure_ascii=False))
            return 0

        parser.error('未知命令')
        return 1

    except KeyboardInterrupt:
        print("\n用户中断")
        return 1
    except (ValueError, EasyArxivError) as e:
        logging.getLogger('easyarxiv.cli').error(f"参数错误: {e}")
        if args.verbose:
            logging.exception("参数错误详情")
        print(f"❌ 参数错误: {e}")
        return 1
    except Exception as e:
        logging.getLogger('easyarxiv.cli').error(f"程序出错: {e}")
        if args.verbose:
            logging.exception("异常堆栈")
        print(f"❌ 程序出错: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
