"""
测试core模块的功能
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from easyarxiv.core import (
    EasyArxivProcessor,
    process_arxiv_paper,
    process_local_directory
)
from easyarxiv.exceptions import EasyArxivError


class TestEasyArxivProcessor:
    """测试EasyArxivProcessor类"""
    
    def test_processor_initialization_default(self):
        """测试使用默认配置初始化处理器"""
        processor = EasyArxivProcessor()
        assert hasattr(processor, 'config')
        assert processor.config.workers == 16  # 默认值
    
    def test_processor_initialization_with_overrides(self):
        """测试使用配置覆盖初始化处理器"""
        processor = EasyArxivProcessor(workers=8, cleanup_temp_files=False)
        assert processor.config.workers == 8
        assert processor.config.cleanup_temp_files == False
    
    @patch('easyarxiv.core.download_paper')
    @patch('easyarxiv.core.translate_directory')
    @patch('easyarxiv.core.find_main_tex_file')
    @patch('easyarxiv.core.add_cjk_support')
    @patch('easyarxiv.core.compile_pdf')
    @patch('easyarxiv.core.cleanup_temp_files')
    def test_process_arxiv_success(self, mock_cleanup, mock_compile, mock_cjk, 
                                  mock_find_tex, mock_translate, mock_download, temp_dir):
        """测试成功处理ArXiv论文"""
        # 设置模拟返回值
        source_dir = temp_dir / "source"
        source_dir.mkdir()
        mock_download.return_value = source_dir
        
        main_tex = temp_dir / "main.tex"
        main_tex.write_text(r"\documentclass{article}")
        mock_find_tex.return_value = main_tex
        
        pdf_path = temp_dir / "output.pdf"
        pdf_path.write_bytes(b"fake pdf")
        mock_compile.return_value = pdf_path
        
        # 执行测试
        processor = EasyArxivProcessor()
        result = processor.process_arxiv("2308.02324", "test.pdf")
        
        # 验证结果
        assert result['success'] == True
        assert result['arxiv_id'] == "2308.02324"
        assert result['pdf_path'] == str(pdf_path)
        assert 'translated_dir' in result
        
        # 验证调用顺序
        mock_download.assert_called_once_with("2308.02324")
        mock_translate.assert_called_once()
        mock_find_tex.assert_called_once()
        mock_cjk.assert_called_once_with(main_tex)
        mock_compile.assert_called_once_with(main_tex, "test.pdf")
        mock_cleanup.assert_called_once()
    
    @patch('easyarxiv.core.download_paper')
    def test_process_arxiv_download_failure(self, mock_download):
        """测试ArXiv下载失败处理"""
        mock_download.side_effect = Exception("Download failed")
        
        processor = EasyArxivProcessor()
        result = processor.process_arxiv("invalid_id")
        
        assert result['success'] == False
        assert result['arxiv_id'] == "invalid_id"
        assert 'error' in result
        assert "Download failed" in result['error']
    
    @patch('easyarxiv.core.translate_directory')
    def test_process_local_success(self, mock_translate, temp_dir):
        """测试成功处理本地目录"""
        # 创建输入目录
        input_dir = temp_dir / "input"
        input_dir.mkdir()
        (input_dir / "main.tex").write_text(r"\documentclass{article}")
        
        with patch('easyarxiv.core.find_main_tex_file') as mock_find_tex, \
             patch('easyarxiv.core.add_cjk_support') as mock_cjk, \
             patch('easyarxiv.core.compile_pdf') as mock_compile, \
             patch('easyarxiv.core.cleanup_temp_files') as mock_cleanup:
            
            # 设置模拟
            main_tex = temp_dir / "translated" / "main.tex"
            mock_find_tex.return_value = main_tex
            
            pdf_path = temp_dir / "output.pdf"
            mock_compile.return_value = pdf_path
            
            # 执行测试
            processor = EasyArxivProcessor()
            result = processor.process_local(str(input_dir), "local.pdf")
            
            # 验证结果
            assert result['success'] == True
            assert result['input_dir'] == str(input_dir)
            assert result['pdf_path'] == str(pdf_path)
            
            # 验证调用
            mock_translate.assert_called_once()
            mock_find_tex.assert_called_once()
            mock_cjk.assert_called_once()
            mock_compile.assert_called_once_with(main_tex, "local.pdf")
            mock_cleanup.assert_called_once()
    
    def test_process_local_nonexistent_directory(self):
        """测试处理不存在的本地目录"""
        processor = EasyArxivProcessor()
        result = processor.process_local("/nonexistent/path")
        
        assert result['success'] == False
        assert 'error' in result
        assert "不存在" in result['error']
    
    @patch('easyarxiv.core.translate_directory')
    @patch('easyarxiv.core.find_main_tex_file')
    def test_process_local_no_tex_file(self, mock_find_tex, mock_translate, temp_dir):
        """测试本地目录中没有tex文件"""
        # 创建输入目录（无tex文件）
        input_dir = temp_dir / "input"
        input_dir.mkdir()
        (input_dir / "readme.txt").write_text("No tex files")
        
        # 模拟找不到tex文件
        from easyarxiv.exceptions import FileNotFoundError
        mock_find_tex.side_effect = FileNotFoundError("未找到tex文件")
        
        processor = EasyArxivProcessor()
        result = processor.process_local(str(input_dir))
        
        assert result['success'] == False
        assert 'error' in result
    
    @patch('easyarxiv.core.find_main_tex_file')
    @patch('easyarxiv.core.add_cjk_support')
    @patch('easyarxiv.core.compile_pdf')
    def test_compile_workflow(self, mock_compile, mock_cjk, mock_find_tex, temp_dir):
        """测试编译工作流程"""
        translated_dir = temp_dir / "translated"
        translated_dir.mkdir()
        
        main_tex = translated_dir / "main.tex"
        main_tex.write_text(r"\documentclass{article}")
        mock_find_tex.return_value = main_tex
        
        pdf_path = temp_dir / "result.pdf"
        mock_compile.return_value = pdf_path
        
        processor = EasyArxivProcessor()
        result = processor._compile_workflow(translated_dir, "output.pdf")
        
        assert result == pdf_path
        mock_find_tex.assert_called_once_with(translated_dir)
        mock_cjk.assert_called_once_with(main_tex)
        mock_compile.assert_called_once_with(main_tex, "output.pdf")
    
    @patch('easyarxiv.core.cleanup_temp_files')
    @patch('shutil.rmtree')
    def test_cleanup_workflow_with_source_removal(self, mock_rmtree, mock_cleanup, temp_dir):
        """测试清理工作流程（删除源码）"""
        source_dir = temp_dir / "source"
        source_dir.mkdir()
        translated_dir = temp_dir / "translated"
        translated_dir.mkdir()
        
        processor = EasyArxivProcessor(keep_source=False)
        processor._cleanup_workflow(source_dir, translated_dir)
        
        mock_cleanup.assert_called_once_with(translated_dir)
        mock_rmtree.assert_called_once_with(source_dir)
    
    @patch('easyarxiv.core.cleanup_temp_files')
    @patch('shutil.rmtree')
    def test_cleanup_workflow_keep_source(self, mock_rmtree, mock_cleanup, temp_dir):
        """测试清理工作流程（保留源码）"""
        source_dir = temp_dir / "source"
        source_dir.mkdir()
        translated_dir = temp_dir / "translated"
        translated_dir.mkdir()
        
        processor = EasyArxivProcessor(keep_source=True)
        processor._cleanup_workflow(source_dir, translated_dir)
        
        mock_cleanup.assert_called_once_with(translated_dir)
        mock_rmtree.assert_not_called()


class TestConvenienceFunctions:
    """测试便捷函数"""
    
    @patch.object(EasyArxivProcessor, 'process_arxiv')
    def test_process_arxiv_paper_function(self, mock_process):
        """测试process_arxiv_paper便捷函数"""
        mock_process.return_value = {'success': True, 'pdf_path': '/fake/path.pdf'}
        
        result = process_arxiv_paper("2308.02324", "output.pdf", workers=8)
        
        assert result['success'] == True
        mock_process.assert_called_once_with("2308.02324", "output.pdf")
    
    @patch.object(EasyArxivProcessor, 'process_local')
    def test_process_local_directory_function(self, mock_process):
        """测试process_local_directory便捷函数"""
        mock_process.return_value = {'success': True, 'pdf_path': '/fake/local.pdf'}
        
        result = process_local_directory("./input", "local.pdf", cleanup_temp_files=False)
        
        assert result['success'] == True
        mock_process.assert_called_once_with("./input", "local.pdf")


class TestProcessorConfiguration:
    """测试处理器配置"""
    
    def test_processor_config_inheritance(self):
        """测试处理器配置继承"""
        # 更新全局配置
        from easyarxiv.config import update_config
        update_config(workers=4)
        
        # 创建处理器应该继承配置
        processor = EasyArxivProcessor()
        assert processor.config.workers == 4
        
        # 创建带配置覆盖的处理器
        processor2 = EasyArxivProcessor(workers=8)
        assert processor2.config.workers == 8
        
        # 恢复配置
        update_config(workers=16)
    
    def test_processor_config_affects_modules(self):
        """测试处理器配置影响模块"""
        processor = EasyArxivProcessor(workers=2, cleanup_temp_files=False)
        
        assert processor.config.workers == 2
        assert processor.config.cleanup_temp_files == False


class TestProcessorIntegration:
    """测试处理器集成功能"""
    
    def test_processor_default_output_names(self, temp_dir):
        """测试处理器默认输出名称"""
        input_dir = temp_dir / "test_paper"
        input_dir.mkdir()
        
        with patch('easyarxiv.core.translate_directory'), \
             patch('easyarxiv.core.find_main_tex_file') as mock_find, \
             patch('easyarxiv.core.add_cjk_support'), \
             patch('easyarxiv.core.compile_pdf') as mock_compile, \
             patch('easyarxiv.core.cleanup_temp_files'):
            
            mock_find.return_value = temp_dir / "main.tex"
            mock_compile.return_value = temp_dir / "output.pdf"
            
            processor = EasyArxivProcessor()
            
            # 测试ArXiv处理默认输出名
            with patch('easyarxiv.core.download_paper', return_value=temp_dir):
                result = processor.process_arxiv("2308.02324")
                mock_compile.assert_called_with(mock_find.return_value, "2308.02324.pdf")
            
            # 重置mock以检查新调用
            mock_compile.reset_mock()
            
            # 测试本地处理默认输出名
            result = processor.process_local(str(input_dir))
            mock_compile.assert_called_with(mock_find.return_value, "test_paper.pdf")
    
    @patch('easyarxiv.core.download_paper')
    @patch('easyarxiv.core.translate_directory')
    @patch('easyarxiv.core.find_main_tex_file')
    @patch('easyarxiv.core.add_cjk_support')
    @patch('easyarxiv.core.compile_pdf')
    @patch('easyarxiv.core.cleanup_temp_files')
    def test_full_arxiv_workflow_integration(self, mock_cleanup, mock_compile, mock_cjk,
                                           mock_find, mock_translate, mock_download, temp_dir):
        """测试完整的ArXiv工作流程集成"""
        # 设置完整的模拟链
        source_dir = temp_dir / "downloaded"
        source_dir.mkdir()
        mock_download.return_value = source_dir
        
        translated_dir = temp_dir / "2308.02324_translated"
        main_tex = translated_dir / "main.tex"
        mock_find.return_value = main_tex
        
        pdf_file = temp_dir / "final.pdf"
        mock_compile.return_value = pdf_file
        
        # 执行完整流程
        processor = EasyArxivProcessor(workers=4, keep_source=False)
        result = processor.process_arxiv("2308.02324", "final.pdf")
        
        # 验证完整的调用链
        mock_download.assert_called_once_with("2308.02324")
        mock_translate.assert_called_once_with(source_dir, Path("2308.02324_translated"))
        mock_find.assert_called_once_with(Path("2308.02324_translated"))
        mock_cjk.assert_called_once_with(main_tex)
        mock_compile.assert_called_once_with(main_tex, "final.pdf")
        mock_cleanup.assert_called_once_with(Path("2308.02324_translated"))
        
        # 验证结果
        assert result['success'] == True
        assert result['arxiv_id'] == "2308.02324"
        assert result['pdf_path'] == str(pdf_file)


class TestErrorHandling:
    """测试错误处理"""
    
    def test_processor_handles_module_errors_gracefully(self):
        """测试处理器优雅处理模块错误"""
        processor = EasyArxivProcessor()
        
        # 模拟下载失败
        with patch('easyarxiv.core.download_paper', side_effect=Exception("Network error")):
            result = processor.process_arxiv("test_id")
            
            assert result['success'] == False
            assert "Network error" in result['error']
    
    def test_processor_preserves_error_information(self):
        """测试处理器保留错误信息"""
        processor = EasyArxivProcessor()
        
        # 模拟特定类型的错误
        from easyarxiv.exceptions import CompilationError
        with patch('easyarxiv.core.download_paper'), \
             patch('easyarxiv.core.translate_directory'), \
             patch('easyarxiv.core.find_main_tex_file'), \
             patch('easyarxiv.core.add_cjk_support'), \
             patch('easyarxiv.core.compile_pdf', side_effect=CompilationError("LaTeX error")):
            
            result = processor.process_arxiv("test_id")
            
            assert result['success'] == False
            assert "LaTeX error" in result['error']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
