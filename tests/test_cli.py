"""
测试cli模块的功能
"""

import pytest
import sys
import logging
from unittest.mock import Mock, patch, MagicMock
from io import StringIO

from easyarxiv.cli import (
    create_parser,
    validate_args,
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
        assert "极简ArXiv论文翻译工具" in parser.description
    
    def test_parser_help_content(self):
        """测试解析器帮助内容"""
        parser = create_parser()
        help_text = parser.format_help()
        
        # 检查重要的帮助信息
        assert "arxiv_id" in help_text
        assert "--local" in help_text
        assert "--output" in help_text
        assert "--workers" in help_text
        assert "--verbose" in help_text
        assert "使用示例" in help_text
    
    def test_parser_arxiv_id_argument(self):
        """测试arxiv_id参数解析"""
        parser = create_parser()
        
        # 测试有效的arxiv_id
        args = parser.parse_args(["2308.02324"])
        assert args.arxiv_id == "2308.02324"
        assert args.local is None
    
    def test_parser_local_argument(self):
        """测试--local参数解析"""
        parser = create_parser()
        
        # 测试本地目录参数
        args = parser.parse_args(["--local", "./paper_dir"])
        assert args.local == "./paper_dir"
        assert args.arxiv_id is None
    
    def test_parser_optional_arguments(self):
        """测试可选参数解析"""
        parser = create_parser()
        
        args = parser.parse_args([
            "2308.02324",
            "--output", "custom.pdf",
            "--workers", "8",
            "--download-dir", "./custom_outputs",
            "--verbose",
            "--no-cleanup",
            "--keep-source"
        ])
        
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
        args = parser.parse_args(["2308.02324"])
        
        assert args.workers == 16
        assert args.download_dir == "./outputs"
        assert args.verbose == False
        assert args.no_cleanup == False
        assert args.keep_source == False


class TestValidateArgs:
    """测试参数验证"""
    
    def test_validate_args_with_arxiv_id(self):
        """测试有效的arxiv_id参数"""
        args = Mock()
        args.arxiv_id = "2308.02324"
        args.local = None
        
        # 不应该抛出异常
        validate_args(args)
    
    def test_validate_args_with_local(self):
        """测试有效的local参数"""
        args = Mock()
        args.arxiv_id = None
        args.local = "./paper_dir"
        
        # 不应该抛出异常
        validate_args(args)
    
    def test_validate_args_no_input(self):
        """测试没有输入参数"""
        args = Mock()
        args.arxiv_id = None
        args.local = None
        
        with pytest.raises(ValueError, match="必须提供ArXiv ID或本地目录路径"):
            validate_args(args)
    
    def test_validate_args_both_inputs(self):
        """测试同时提供两种输入"""
        args = Mock()
        args.arxiv_id = "2308.02324"
        args.local = "./paper_dir"
        
        with pytest.raises(ValueError, match="不能同时提供ArXiv ID和本地目录路径"):
            validate_args(args)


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
    """测试主函数"""
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    @patch('easyarxiv.cli.setup_logging')
    def test_main_arxiv_success(self, mock_setup_logging, mock_processor_class):
        """测试成功处理ArXiv论文"""
        # 模拟处理器
        mock_processor = Mock()
        mock_processor.process_arxiv.return_value = {
            'success': True,
            'pdf_path': '/fake/output.pdf'
        }
        mock_processor_class.return_value = mock_processor
        
        # 模拟命令行参数
        test_args = ["easyarxiv", "2308.02324", "--output", "test.pdf"]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 0
        mock_processor.process_arxiv.assert_called_once_with("2308.02324", "test.pdf")
        mock_setup_logging.assert_called_once()
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    @patch('easyarxiv.cli.setup_logging')
    def test_main_local_success(self, mock_setup_logging, mock_processor_class):
        """测试成功处理本地目录"""
        # 模拟处理器
        mock_processor = Mock()
        mock_processor.process_local.return_value = {
            'success': True,
            'pdf_path': '/fake/local.pdf'
        }
        mock_processor_class.return_value = mock_processor
        
        # 模拟命令行参数
        test_args = ["easyarxiv", "--local", "./paper_dir"]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 0
        mock_processor.process_local.assert_called_once_with("./paper_dir", None)
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    def test_main_processing_failure(self, mock_processor_class):
        """测试处理失败"""
        # 模拟处理器返回失败
        mock_processor = Mock()
        mock_processor.process_arxiv.return_value = {
            'success': False,
            'error': 'Test processing error'
        }
        mock_processor_class.return_value = mock_processor
        
        test_args = ["easyarxiv", "invalid_id"]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 1
    
    def test_main_invalid_arguments(self):
        """测试无效参数"""
        # 没有提供任何参数
        test_args = ["easyarxiv"]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 1
    
    def test_main_keyboard_interrupt(self):
        """测试用户中断"""
        test_args = ["easyarxiv", "2308.02324"]
        
        with patch('easyarxiv.cli.validate_args', side_effect=KeyboardInterrupt()):
            with patch.object(sys, 'argv', test_args):
                result = main()
        
        assert result == 1
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    def test_main_easyarxiv_error(self, mock_processor_class):
        """测试EasyArxiv相关错误"""
        mock_processor_class.side_effect = EasyArxivError("Test EasyArxiv error")
        
        test_args = ["easyarxiv", "2308.02324"]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 1
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    def test_main_unexpected_error(self, mock_processor_class):
        """测试意外错误"""
        mock_processor_class.side_effect = RuntimeError("Unexpected error")
        
        test_args = ["easyarxiv", "2308.02324"]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 1
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    def test_main_verbose_error_output(self, mock_processor_class):
        """测试详细错误输出"""
        mock_processor_class.side_effect = RuntimeError("Test error")
        
        test_args = ["easyarxiv", "2308.02324", "--verbose"]
        
        with patch.object(sys, 'argv', test_args):
            with patch('traceback.print_exc') as mock_traceback:
                result = main()
        
        assert result == 1
        mock_traceback.assert_called_once()


class TestCLIIntegration:
    """测试CLI集成功能"""
    
    def test_cli_config_integration(self):
        """测试CLI配置集成"""
        from easyarxiv.config import get_config
        
        test_args = ["easyarxiv", "2308.02324", "--workers", "4", "--verbose"]
        
        with patch('easyarxiv.cli.EasyArxivProcessor') as mock_processor_class:
            mock_processor = Mock()
            mock_processor.process_arxiv.return_value = {'success': True, 'pdf_path': '/fake.pdf'}
            mock_processor_class.return_value = mock_processor
            
            with patch.object(sys, 'argv', test_args):
                main()
        
        # 验证配置被正确设置
        config = get_config()
        assert config.workers == 4
        assert config.log_level == logging.DEBUG
    
    @patch('easyarxiv.cli.EasyArxivProcessor')
    def test_cli_output_capture(self, mock_processor_class):
        """测试CLI输出捕获"""
        mock_processor = Mock()
        mock_processor.process_arxiv.return_value = {
            'success': True,
            'pdf_path': '/test/output.pdf'
        }
        mock_processor_class.return_value = mock_processor
        
        test_args = ["easyarxiv", "2308.02324"]
        
        # 捕获stdout
        with patch.object(sys, 'argv', test_args):
            with patch('builtins.print') as mock_print:
                result = main()
        
        assert result == 0
        # 验证成功消息被打印
        mock_print.assert_called()
        call_args = [call[0][0] for call in mock_print.call_args_list]
        success_calls = [arg for arg in call_args if "处理完成" in arg and "PDF文件" in arg]
        assert len(success_calls) > 0


class TestCLIEdgeCases:
    """测试CLI边界情况"""
    
    def test_empty_arxiv_id(self):
        """测试空ArXiv ID"""
        test_args = ["easyarxiv", ""]
        
        with patch.object(sys, 'argv', test_args):
            result = main()
        
        assert result == 1
    
    def test_very_long_arguments(self):
        """测试非常长的参数"""
        long_path = "a" * 1000
        test_args = ["easyarxiv", "--local", long_path]
        
        with patch.object(sys, 'argv', test_args):
            with patch('easyarxiv.cli.EasyArxivProcessor') as mock_processor_class:
                mock_processor = Mock()
                mock_processor.process_local.return_value = {'success': True, 'pdf_path': '/fake.pdf'}
                mock_processor_class.return_value = mock_processor
                
                result = main()
        
        assert result == 0
        mock_processor_class.return_value.process_local.assert_called_once_with(long_path, None)
    
    def test_special_characters_in_paths(self):
        """测试路径中的特殊字符"""
        special_path = "./测试目录/paper with spaces & symbols!"
        test_args = ["easyarxiv", "--local", special_path]
        
        with patch.object(sys, 'argv', test_args):
            with patch('easyarxiv.cli.EasyArxivProcessor') as mock_processor_class:
                mock_processor = Mock()
                mock_processor.process_local.return_value = {'success': True, 'pdf_path': '/fake.pdf'}
                mock_processor_class.return_value = mock_processor
                
                result = main()
        
        assert result == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
