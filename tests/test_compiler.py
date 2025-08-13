"""
测试compiler模块的功能
"""

import pytest
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from easyarxiv.compiler import LatexCompiler, compile_pdf
from easyarxiv.exceptions import CompilationError


class TestLatexCompiler:
    """测试LatexCompiler类"""
    
    def test_compiler_initialization(self):
        """测试编译器初始化"""
        compiler = LatexCompiler()
        assert hasattr(compiler, 'config')
    
    @patch('subprocess.run')
    def test_compile_success(self, mock_run, temp_dir):
        """测试成功编译"""
        # 创建测试tex文件
        tex_file = temp_dir / "test.tex"
        tex_file.write_text(r"""
\documentclass{article}
\begin{document}
Hello World
\end{document}
""")
        
        # 模拟成功的编译结果
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "LaTeX compilation successful"
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        # 模拟生成的PDF文件
        pdf_file = temp_dir / "test.pdf"
        pdf_file.write_bytes(b"fake pdf content")
        
        compiler = LatexCompiler()
        result = compiler.compile(tex_file)
        
        assert result == pdf_file
        assert pdf_file.exists()
        
        # 验证命令调用
        mock_run.assert_called_once()
        call_args = mock_run.call_args
        assert "pdflatex" in call_args[0][0]
        assert "test.tex" in call_args[0][0]
    
    @patch('subprocess.run')
    def test_compile_with_custom_output_name(self, mock_run, temp_dir):
        """测试使用自定义输出文件名编译"""
        # 创建测试文件
        tex_file = temp_dir / "test.tex"
        tex_file.write_text(r"\documentclass{article}\begin{document}\end{document}")
        
        # 模拟编译成功
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        # 创建生成的PDF
        generated_pdf = temp_dir / "test.pdf"
        generated_pdf.write_bytes(b"pdf content")
        
        compiler = LatexCompiler()
        custom_name = "custom_output.pdf"
        result = compiler.compile(tex_file, custom_name)
        
        # 验证PDF被重命名
        expected_path = Path.cwd() / custom_name
        assert str(result) == str(expected_path)
    
    @patch('subprocess.run')
    def test_compile_no_pdf_generated(self, mock_run, temp_dir):
        """测试编译后没有生成PDF文件"""
        tex_file = temp_dir / "test.tex"
        tex_file.write_text(r"\documentclass{article}")
        
        # 模拟编译过程但没有生成PDF
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "LaTeX Error"
        mock_run.return_value = mock_result
        
        compiler = LatexCompiler()
        
        with pytest.raises(CompilationError, match="未找到生成的PDF文件"):
            compiler.compile(tex_file)
    
    def test_run_compilation_command_construction(self, temp_dir):
        """测试编译命令构造"""
        tex_file = temp_dir / "test.tex"
        tex_file.write_text(r"\documentclass{article}")
        
        compiler = LatexCompiler()
        
        with patch('subprocess.run') as mock_run:
            mock_result = Mock()
            mock_result.returncode = 0
            mock_result.stdout = ""
            mock_result.stderr = ""
            mock_run.return_value = mock_result
            
            # 创建假的PDF文件以避免"未找到PDF"错误
            pdf_file = temp_dir / "test.pdf"
            pdf_file.write_bytes(b"fake pdf")
            
            compiler._run_compilation(tex_file)
            
            # 验证命令参数
            call_args = mock_run.call_args
            cmd = call_args[0][0]
            assert cmd[0] == "pdflatex"
            assert "-interaction=nonstopmode" in cmd
            assert "test.tex" in cmd
            assert call_args[1]['cwd'] == tex_file.parent
    
    def test_check_compilation_result_with_warnings(self, temp_dir):
        """测试检查编译结果和警告处理"""
        compiler = LatexCompiler()
        
        # 模拟有警告的编译结果
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "LaTeX Warning: Some warning"
        mock_result.stderr = "Warning message"
        
        # 不应该抛出异常
        compiler._check_compilation_result(mock_result, temp_dir)
    
    def test_check_compilation_result_with_errors(self, temp_dir):
        """测试检查编译结果和错误处理"""
        compiler = LatexCompiler()
        
        # 模拟有错误的编译结果
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "LaTeX Error: Fatal error"
        
        # 应该记录警告但不抛出异常（因为可能仍然生成了PDF）
        compiler._check_compilation_result(mock_result, temp_dir)
    
    def test_rename_pdf_success(self, temp_dir):
        """测试成功重命名PDF"""
        # 创建原始PDF
        original_pdf = temp_dir / "original.pdf"
        original_pdf.write_bytes(b"pdf content")
        
        compiler = LatexCompiler()
        target_name = str(temp_dir / "renamed.pdf")
        
        result = compiler._rename_pdf(original_pdf, target_name)
        
        assert result == Path(target_name)
        assert Path(target_name).exists()
        assert not original_pdf.exists()
    
    def test_rename_pdf_failure(self, temp_dir):
        """测试重命名PDF失败时的处理"""
        # 创建原始PDF
        original_pdf = temp_dir / "original.pdf"
        original_pdf.write_bytes(b"pdf content")
        
        compiler = LatexCompiler()
        
        # 模拟重命名失败（目标路径无效）
        with patch('shutil.move', side_effect=OSError("Permission denied")):
            result = compiler._rename_pdf(original_pdf, "/invalid/path/target.pdf")
            
            # 应该返回原始路径
            assert result == original_pdf
            assert original_pdf.exists()
    
    def test_rename_pdf_relative_path(self, temp_dir):
        """测试使用相对路径重命名PDF"""
        original_pdf = temp_dir / "original.pdf"
        original_pdf.write_bytes(b"pdf content")
        
        compiler = LatexCompiler()
        
        # 切换到临时目录以测试相对路径
        import os
        old_cwd = os.getcwd()
        try:
            os.chdir(temp_dir)
            result = compiler._rename_pdf(original_pdf, "relative.pdf")
            
            expected_path = Path.cwd() / "relative.pdf"
            assert result == expected_path
            assert expected_path.exists()
        finally:
            os.chdir(old_cwd)


class TestCompilerConfiguration:
    """测试编译器配置"""
    
    def test_compiler_uses_config_values(self):
        """测试编译器使用配置值"""
        from easyarxiv.config import update_config
        
        # 更新配置
        update_config(
            latex_engine="xelatex",
            latex_interaction="batchmode"
        )
        
        compiler = LatexCompiler()
        assert compiler.config.latex_engine == "xelatex"
        assert compiler.config.latex_interaction == "batchmode"
        
        # 恢复默认配置
        update_config(
            latex_engine="pdflatex",
            latex_interaction="nonstopmode"
        )
    
    @patch('subprocess.run')
    def test_compiler_uses_custom_engine(self, mock_run, temp_dir):
        """测试使用自定义LaTeX引擎"""
        from easyarxiv.config import update_config
        
        # 设置自定义引擎
        update_config(latex_engine="xelatex")
        
        tex_file = temp_dir / "test.tex"
        tex_file.write_text(r"\documentclass{article}")
        
        # 模拟编译
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        # 创建假PDF
        pdf_file = temp_dir / "test.pdf"
        pdf_file.write_bytes(b"fake pdf")
        
        compiler = LatexCompiler()
        compiler._run_compilation(tex_file)
        
        # 验证使用了自定义引擎
        call_args = mock_run.call_args
        cmd = call_args[0][0]
        assert cmd[0] == "xelatex"
        
        # 恢复配置
        update_config(latex_engine="pdflatex")


class TestCompilePdfFunction:
    """测试compile_pdf便捷函数"""
    
    @patch.object(LatexCompiler, 'compile')
    def test_compile_pdf_function(self, mock_compile):
        """测试便捷函数调用"""
        mock_compile.return_value = Path("/fake/output.pdf")
        
        tex_file = Path("test.tex")
        result = compile_pdf(tex_file, "output.pdf")
        
        assert result == Path("/fake/output.pdf")
        mock_compile.assert_called_once_with(tex_file, "output.pdf")
    
    @patch.object(LatexCompiler, 'compile')
    def test_compile_pdf_function_no_output_name(self, mock_compile):
        """测试便捷函数不指定输出名称"""
        mock_compile.return_value = Path("/fake/test.pdf")
        
        tex_file = Path("test.tex")
        result = compile_pdf(tex_file)
        
        assert result == Path("/fake/test.pdf")
        mock_compile.assert_called_once_with(tex_file, None)


class TestCompilerIntegration:
    """测试编译器集成功能"""
    
    @patch('subprocess.run')
    def test_full_compilation_workflow(self, mock_run, temp_dir):
        """测试完整的编译工作流程"""
        # 创建完整的LaTeX文档
        tex_file = temp_dir / "document.tex"
        tex_file.write_text(r"""
\documentclass{article}
\usepackage{CJKutf8}
\begin{document}
\begin{CJK}{UTF8}{gbsn}
\title{测试文档}
\author{测试作者}
\maketitle

\section{介绍}
这是一个测试文档。

\section{内容}
文档的主要内容在这里。

\end{CJK}
\end{document}
""")
        
        # 模拟成功编译
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "This is pdfTeX"
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        # 创建编译后的PDF
        pdf_file = temp_dir / "document.pdf"
        pdf_file.write_bytes(b"fake pdf content with chinese support")
        
        # 执行编译
        result = compile_pdf(tex_file, "final_document.pdf")
        
        # 验证结果
        expected_path = Path.cwd() / "final_document.pdf"
        assert str(result) == str(expected_path)
        
        # 验证命令被正确调用
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "pdflatex" in call_args
        assert "-interaction=nonstopmode" in call_args
        assert "document.tex" in call_args
    
    def test_compiler_error_handling(self, temp_dir):
        """测试编译器错误处理"""
        tex_file = temp_dir / "bad.tex"
        tex_file.write_text(r"\invalid{latex}")
        
        compiler = LatexCompiler()
        
        with patch('subprocess.run') as mock_run:
            # 模拟编译失败且没有生成PDF
            mock_result = Mock()
            mock_result.returncode = 1
            mock_result.stdout = ""
            mock_result.stderr = "LaTeX Error: Undefined control sequence"
            mock_run.return_value = mock_result
            
            with pytest.raises(CompilationError, match="编译.*失败"):
                compiler.compile(tex_file)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
