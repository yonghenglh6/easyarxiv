"""
测试新子命令式 CLI（基于 EasyArxivPaper）
"""

import pytest
import sys
import logging
from unittest.mock import Mock, patch
from io import StringIO

from easyarxiv.cli import (
    create_parser,
    setup_config,
    main
)
from easyarxiv.exceptions import EasyArxivError


class TestCreateParser:
    """测试命令行解析器创建"""
    
    def test_create_parser_basic(self):
        """测试基本解析器创建"""
        parser = create_parser()
        assert parser.prog == "easyarxiv"
        assert "下载/翻译/结构化/Markdown 工具" in parser.description
    
    def test_parser_help_content(self):
        """测试解析器帮助内容"""
        parser = create_parser()
        help_text = parser.format_help()
        
        # 检查重要的帮助信息与子命令
        assert "ensure_assets" in help_text
        assert "original_pdf" in help_text
        assert "translate_to_cn" in help_text
        assert "to_markdown" in help_text
        assert "parse_structure" in help_text
        assert "--workers" in help_text
        assert "--verbose" in help_text
        assert "使用示例" in help_text
    
    def test_parser_subcommands(self):
        """测试子命令解析"""
        parser = create_parser()
        args = parser.parse_args(["ensure_assets", "2308.02324"])
        assert args.command == "ensure_assets" and args.arxiv_id == "2308.02324"
        args = parser.parse_args(["original_pdf", "2308.02324"])
        assert args.command == "original_pdf"
        args = parser.parse_args(["translate_to_cn", "2308.02324", "-o", "x.pdf"])
        assert args.command == "translate_to_cn" and args.output == "x.pdf"
        args = parser.parse_args(["to_markdown", "2308.02324", "--out", "m.md"])
        assert args.command == "to_markdown" and args.out == "m.md"
        args = parser.parse_args(["parse_structure", "2308.02324", "--no-llm"])
        assert args.command == "parse_structure" and args.no_llm is True
    
    def test_parser_local_argument(self):
        """测试--local参数解析"""
        parser = create_parser()
        # 新 CLI 不再支持 --local，应报错
        with pytest.raises(SystemExit):
            parser.parse_args(["--local", "./paper_dir"])
    
    def test_parser_optional_arguments(self):
        """测试可选参数解析"""
        parser = create_parser()
        
        args = parser.parse_args([
            "--workers", "8",
            "--download-dir", "./custom_outputs",
            "--verbose",
            "--no-cleanup",
            "--keep-source",
            "translate_to_cn", "2308.02324",
            "--output", "custom.pdf",
        ])
        
        assert args.command == "translate_to_cn"
        assert args.arxiv_id == "2308.02324"
        assert args.output == "custom.pdf"
        assert args.workers == 8
        assert args.download_dir == "./custom_outputs"
        assert args.verbose == True
        assert args.no_cleanup == True
        assert args.keep_source == True
    
    def test_parser_default_values(self):
        """测试默认值"""
        parser = create_parser()
        args = parser.parse_args(["translate_to_cn", "2308.02324"])

        assert args.workers == 16
        assert args.download_dir == "./outputs"
        assert args.verbose == False
        assert args.no_cleanup == False
        assert args.keep_source == False


class TestSetupConfig:
    """测试配置设置"""
    
    def test_setup_config_basic(self):
        """测试基本配置设置"""
        args = Mock()
        args.workers = 8
        args.download_dir = "./test_downloads"
        args.no_cleanup = False
        args.keep_source = True
        args.verbose = False
        
        from easyarxiv.config import get_config
        
        # 记录原始配置
        original_workers = get_config().workers
        
        setup_config(args)
        
        config = get_config()
        assert config.workers == 8
        assert str(config.download_dir) in ("./test_downloads", "test_downloads")
        assert config.cleanup_temp_files == True  # not args.no_cleanup
        assert config.keep_source == True
        assert config.log_level == logging.INFO  # not verbose
        
        # 恢复配置
        from easyarxiv.config import update_config
        update_config(workers=original_workers)


    def test_setup_config_verbose(self):
        """测试详细模式配置"""
        args = Mock()
        args.workers = 16
        args.download_dir = "./outputs"
        args.no_cleanup = False
        args.keep_source = False
        args.verbose = True
        
        from easyarxiv.config import get_config
        
        setup_config(args)
        
        config = get_config()
        assert config.log_level == logging.DEBUG
    
    def test_setup_config_no_cleanup(self):
        """测试禁用清理配置"""
        args = Mock()
        args.workers = 16
        args.download_dir = "./outputs"
        args.no_cleanup = True
        args.keep_source = False
        args.verbose = False
        
        from easyarxiv.config import get_config
        
        setup_config(args)
        
        config = get_config()
        assert config.cleanup_temp_files == False


class TestMainFunction:
    """测试主函数（子命令）"""
    
    @patch('easyarxiv.cli.EasyArxivPaper')
    @patch('easyarxiv.cli.setup_logging')
    def test_main_ensure_assets(self, mock_setup_logging, mock_paper_class):
        mock_paper = Mock()
        mock_paper.ensure_assets.return_value = None
        mock_paper_class.return_value = mock_paper
        test_args = ["easyarxiv", "ensure_assets", "2308.02324"]
        with patch.object(sys, 'argv', test_args):
            result = main()
        assert result == 0
        mock_paper.ensure_assets.assert_called_once()
        mock_setup_logging.assert_called_once()
    
    @patch('easyarxiv.cli.EasyArxivPaper')
    def test_main_original_pdf(self, mock_paper_class):
        mock_paper = Mock()
        mock_paper.get_original_pdf.return_value = "/fake/original.pdf"
        mock_paper_class.return_value = mock_paper
        test_args = ["easyarxiv", "original_pdf", "2308.02324"]
        with patch.object(sys, 'argv', test_args):
            result = main()
        assert result == 0
        mock_paper.get_original_pdf.assert_called_once()
    
    @patch('easyarxiv.cli.EasyArxivPaper')
    def test_main_translate_to_cn(self, mock_paper_class, tmp_path):
        mock_paper = Mock()
        mock_paper.get_translated_pdf.return_value = str(tmp_path / "gen.pdf")
        (tmp_path / "gen.pdf").write_text("pdf")
        mock_paper_class.return_value = mock_paper
        test_args = ["easyarxiv", "-d", str(tmp_path), "translate_to_cn", "2308.02324", "-o", "out.pdf"]
        with patch.object(sys, 'argv', test_args):
            result = main()
        assert result == 0
        mock_paper.get_translated_pdf.assert_called_once()
        assert (tmp_path / "2308.02324" / "out.pdf").exists()
    
    @patch('easyarxiv.cli.EasyArxivPaper')
    def test_main_to_markdown(self, mock_paper_class, tmp_path):
        mock_paper = Mock()
        mock_paper.to_markdown.return_value = str(tmp_path / "m.md")
        (tmp_path / "m.md").write_text("md")
        mock_paper_class.return_value = mock_paper
        test_args = ["easyarxiv", "to_markdown", "2308.02324", "--out", str(tmp_path / "out.md")]
        with patch.object(sys, 'argv', test_args):
            result = main()
        assert result == 0
        mock_paper.to_markdown.assert_called_once()
    
    @patch('easyarxiv.cli.EasyArxivPaper')
    def test_main_parse_structure(self, mock_paper_class):
        mock_paper = Mock()
        mock_paper.parse_structure_fine.return_value = {"standard": {"title": "x"}}
        mock_paper_class.return_value = mock_paper
        test_args = ["easyarxiv", "parse_structure", "2308.02324", "--no-llm"]
        with patch.object(sys, 'argv', test_args):
            result = main()
        assert result == 0
        mock_paper.parse_structure_fine.assert_called_once_with(use_llm=False)


class TestCLIIntegration:
    """测试CLI集成功能"""
    
    def test_cli_config_integration(self):
        """测试CLI配置集成"""
        from easyarxiv.config import get_config
        
        test_args = ["easyarxiv", "--workers", "4", "--verbose", "ensure_assets", "2308.02324"]
        
        with patch('easyarxiv.cli.EasyArxivPaper') as mock_paper_class:
            mock_paper = Mock()
            mock_paper_class.return_value = mock_paper
            
            with patch.object(sys, 'argv', test_args):
                main()
        
        # 验证配置被正确设置
        config = get_config()
        assert config.workers == 4
        assert config.log_level == logging.DEBUG
    
    @patch('easyarxiv.cli.EasyArxivPaper')
    def test_cli_output_capture(self, mock_paper_class):
        """测试CLI输出捕获（original_pdf 路径打印）"""
        mock_paper = Mock()
        mock_paper.get_original_pdf.return_value = "/test/output.pdf"
        mock_paper_class.return_value = mock_paper
        
        test_args = ["easyarxiv", "original_pdf", "2308.02324"]
        
        # 捕获stdout
        with patch.object(sys, 'argv', test_args):
            with patch('builtins.print') as mock_print:
                result = main()
        
        assert result == 0
        mock_print.assert_any_call("/test/output.pdf")


class TestCLIEdgeCases:
    """测试CLI边界情况"""
    
    def test_missing_arxiv_id(self):
        """测试缺少 ID时出错"""
        test_args = ["easyarxiv", "ensure_assets"]
        with patch.object(sys, 'argv', test_args):
            with pytest.raises(SystemExit):
                main()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
