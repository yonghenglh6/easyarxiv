"""
测试translator模块的功能
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from concurrent.futures import Future

from easyarxiv.translator import (
    LatexTranslator,
    DirectoryTranslator,
    translate_directory,
    translate_text
)
from easyarxiv.exceptions import TranslationError


class TestLatexTranslator:
    """测试LatexTranslator类"""
    
    def test_translator_initialization(self):
        """测试翻译器初始化"""
        translator = LatexTranslator()
        assert hasattr(translator, 'config')
    
    def test_translate_content_empty_string(self):
        """测试翻译空字符串"""
        translator = LatexTranslator()
        result = translator.translate_content("")
        assert result == ""
        
        result = translator.translate_content("   ")
        assert result == "   "
    
    @patch('easyarxiv.translator.query_v2')
    def test_translate_content_success(self, mock_query):
        """测试成功翻译内容"""
        # 模拟AI响应
        mock_response = '''```json
{
  "translated_text": "\\\\section{介绍}\\\\n这是一个测试翻译。"
}
```'''
        mock_query.chat.return_value = mock_response
        
        translator = LatexTranslator()
        result = translator.translate_content(r"\section{Introduction}" + "\nThis is a test translation.")
        
        # 验证mock被调用
        mock_query.chat.assert_called_once()
        assert "介绍" in result
        assert "测试翻译" in result
    
    @patch('easyarxiv.translator.query_v2')
    def test_translate_content_api_error(self, mock_query):
        """测试API错误时返回原文"""
        mock_query.chat.side_effect = Exception("API Error")
        
        translator = LatexTranslator()
        original_text = r"\section{Introduction}"
        result = translator.translate_content(original_text)
        
        assert result == original_text
    
    @patch('easyarxiv.translator.query_v2')
    def test_translate_content_invalid_response(self, mock_query):
        """测试无效响应时返回原文"""
        mock_query.chat.return_value = "Invalid JSON response"
        
        translator = LatexTranslator()
        original_text = r"\section{Introduction}"
        result = translator.translate_content(original_text)
        
        assert result == original_text
    
    def test_build_translation_prompt(self):
        """测试构建翻译提示"""
        translator = LatexTranslator()
        content = r"\section{Test}"
        prompt = translator._build_translation_prompt(content)
        
        assert "LaTeX论文翻译专家" in prompt
        assert content in prompt
        assert "JSON格式" in prompt
    
    def test_extract_translation_success(self):
        """测试成功提取翻译结果"""
        translator = LatexTranslator()
        
        # 测试标准JSON代码块
        response1 = '''```json
{
  "translated_text": "翻译结果"
}
```'''
        result1 = translator._extract_translation(response1)
        assert result1 == "翻译结果"
        
        # 测试无换行的JSON代码块
        response2 = '```json{"translated_text": "翻译结果2"}```'
        result2 = translator._extract_translation(response2)
        assert result2 == "翻译结果2"
    
    def test_extract_translation_failure(self):
        """测试提取翻译结果失败"""
        translator = LatexTranslator()
        
        # 测试无效JSON
        assert translator._extract_translation("invalid json") is None
        
        # 测试缺少字段
        response = '''```json
{
  "wrong_field": "value"
}
```'''
        assert translator._extract_translation(response) is None
        
        # 测试空响应
        assert translator._extract_translation("") is None


class TestDirectoryTranslator:
    """测试DirectoryTranslator类"""
    
    def test_directory_translator_initialization(self):
        """测试目录翻译器初始化"""
        translator = DirectoryTranslator()
        assert hasattr(translator, 'config')
        assert hasattr(translator, 'latex_translator')
        assert isinstance(translator.latex_translator, LatexTranslator)
    
    def test_collect_tasks(self, multi_tex_directory):
        """测试收集文件任务"""
        translator = DirectoryTranslator()
        output_dir = multi_tex_directory.parent / "output"
        
        tasks = translator._collect_tasks(multi_tex_directory, output_dir)
        
        # 应该收集所有文件
        assert len(tasks) >= 4  # main.tex, section1.tex, other.tex, README.md, image.png
        
        # 检查任务结构
        tex_tasks = [task for task in tasks if task[2]]  # need_translate=True
        copy_tasks = [task for task in tasks if not task[2]]  # need_translate=False
        
        assert len(tex_tasks) >= 3  # tex files
        assert len(copy_tasks) >= 2  # non-tex files
    
    @patch.object(LatexTranslator, 'translate_content')
    def test_process_file_translate(self, mock_translate, temp_dir):
        """测试处理需要翻译的文件"""
        mock_translate.return_value = "翻译后的内容"
        
        # 创建源文件
        src_file = temp_dir / "source.tex"
        src_file.write_text(r"\section{Original}")
        
        # 设置目标路径
        dst_file = temp_dir / "output.tex"
        
        translator = DirectoryTranslator()
        translator._process_file((src_file, dst_file, True))  # need_translate=True
        
        # 验证结果
        assert dst_file.exists()
        assert dst_file.read_text() == "翻译后的内容"
        mock_translate.assert_called_once_with(r"\section{Original}")
    
    def test_process_file_copy(self, temp_dir):
        """测试处理不需要翻译的文件"""
        # 创建源文件
        src_file = temp_dir / "source.md"
        src_file.write_text("# Original Content")
        
        # 设置目标路径
        dst_file = temp_dir / "output.md"
        
        translator = DirectoryTranslator()
        translator._process_file((src_file, dst_file, False))  # need_translate=False
        
        # 验证结果
        assert dst_file.exists()
        assert dst_file.read_text() == "# Original Content"
    
    @patch.object(LatexTranslator, 'translate_content')
    def test_process_file_translation_error_fallback(self, mock_translate, temp_dir):
        """测试翻译失败时的回退策略"""
        mock_translate.side_effect = Exception("Translation failed")
        
        # 创建源文件
        src_file = temp_dir / "source.tex"
        original_content = r"\section{Original}"
        src_file.write_text(original_content)
        
        # 设置目标路径
        dst_file = temp_dir / "output.tex"
        
        translator = DirectoryTranslator()
        
        # 应该抛出异常但文件已复制
        with pytest.raises(Exception):
            translator._process_file((src_file, dst_file, True))
        
        # 验证原文件被复制
        assert dst_file.exists()
        assert dst_file.read_text() == original_content
    
    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch.object(DirectoryTranslator, '_process_file')
    def test_translate_directory_workflow(self, mock_process, mock_executor, temp_dir):
        """测试翻译目录的完整工作流程"""
        # 设置模拟
        mock_future = Mock()
        mock_future.result.return_value = None
        mock_executor.return_value.__enter__.return_value.submit.return_value = mock_future
        mock_executor.return_value.__enter__.return_value.as_completed.return_value = [mock_future]
        
        # 创建输入目录
        input_dir = temp_dir / "input"
        input_dir.mkdir()
        (input_dir / "test.tex").write_text(r"\section{Test}")
        
        output_dir = temp_dir / "output"
        
        translator = DirectoryTranslator()
        translator.translate(input_dir, output_dir)
        
        # 验证输出目录被创建
        assert output_dir.exists()
        
        # 验证处理文件被调用
        assert mock_process.called
    
    def test_translate_cleans_existing_output(self, temp_dir):
        """测试翻译时清理已存在的输出目录"""
        # 创建输入目录
        input_dir = temp_dir / "input"
        input_dir.mkdir()
        (input_dir / "test.tex").write_text(r"\section{Test}")
        
        # 创建已存在的输出目录和文件
        output_dir = temp_dir / "output"
        output_dir.mkdir()
        old_file = output_dir / "old.txt"
        old_file.write_text("old content")
        
        translator = DirectoryTranslator()
        
        # 由于会调用实际的翻译API，我们使用mock
        with patch.object(translator.latex_translator, 'translate_content', return_value="translated"):
            translator.translate(input_dir, output_dir)
        
        # 验证旧文件被清理
        assert not old_file.exists()
        # 验证新文件存在
        assert (output_dir / "test.tex").exists()


class TestConvenienceFunctions:
    """测试便捷函数"""
    
    @patch.object(DirectoryTranslator, 'translate')
    def test_translate_directory_function(self, mock_translate):
        """测试translate_directory便捷函数"""
        input_dir = Path("input")
        output_dir = Path("output")
        
        translate_directory(input_dir, output_dir)
        
        mock_translate.assert_called_once_with(input_dir, output_dir)
    
    @patch.object(LatexTranslator, 'translate_content')
    def test_translate_text_function(self, mock_translate):
        """测试translate_text便捷函数"""
        mock_translate.return_value = "翻译结果"
        
        result = translate_text("test content")
        
        assert result == "翻译结果"
        mock_translate.assert_called_once_with("test content")


class TestTranslatorIntegration:
    """测试翻译器集成功能"""
    
    def test_translator_uses_config(self):
        """测试翻译器使用配置"""
        from easyarxiv.config import update_config
        
        # 更新配置
        update_config(workers=4)
        
        translator = DirectoryTranslator()
        assert translator.config.workers == 4
        
        # 恢复配置
        update_config(workers=16)
    
    @patch('easyarxiv.translator.query_v2')
    def test_real_translation_workflow(self, mock_query, temp_dir):
        """测试真实的翻译工作流程"""
        # 模拟AI响应
        mock_query.chat.return_value = '''```json
{
  "translated_text": "\\\\section{介绍}\\\\n这是翻译后的内容。"
}
```'''
        
        # 创建输入目录和文件
        input_dir = temp_dir / "input"
        input_dir.mkdir()
        
        tex_file = input_dir / "main.tex"
        tex_file.write_text(r"""
\documentclass{article}
\begin{document}
\section{Introduction}
This is some content.
\end{document}
""")
        
        non_tex_file = input_dir / "README.md"
        non_tex_file.write_text("# Project README")
        
        # 执行翻译
        output_dir = temp_dir / "output"
        translate_directory(input_dir, output_dir)
        
        # 验证结果
        assert (output_dir / "main.tex").exists()
        assert (output_dir / "README.md").exists()
        
        # 验证tex文件被翻译
        translated_content = (output_dir / "main.tex").read_text()
        assert "介绍" in translated_content
        
        # 验证非tex文件被复制
        copied_content = (output_dir / "README.md").read_text()
        assert copied_content == "# Project README"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
