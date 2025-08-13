"""
测试utils模块的功能
"""

import pytest
import logging
from pathlib import Path
from unittest.mock import patch, MagicMock

from easyarxiv.utils import (
    setup_logging,
    find_main_tex_file,
    should_translate_file,
    cleanup_temp_files,
    add_cjk_support,
    has_chinese_characters
)
from easyarxiv.exceptions import FileNotFoundError


class TestSetupLogging:
    """测试日志设置功能"""
    
    def test_setup_logging_default_level(self):
        """测试默认日志级别设置"""
        setup_logging()
        logger = logging.getLogger('easyarxiv')
        assert logger.level <= logging.INFO
        assert len(logger.handlers) > 0
    
    def test_setup_logging_custom_level(self):
        """测试自定义日志级别"""
        setup_logging(logging.DEBUG)
        logger = logging.getLogger('easyarxiv')
        assert logger.level == logging.DEBUG
    
    def test_setup_logging_no_duplicate_handlers(self):
        """测试重复调用不会创建重复的处理器"""
        setup_logging()
        initial_handlers = len(logging.getLogger('easyarxiv').handlers)
        setup_logging()
        final_handlers = len(logging.getLogger('easyarxiv').handlers)
        assert initial_handlers == final_handlers


class TestFindMainTexFile:
    """测试查找主tex文件功能"""
    
    def test_find_main_tex_with_documentclass(self, temp_dir):
        """测试找到包含documentclass的主文件"""
        # 创建主文件（包含documentclass）
        main_tex = temp_dir / "main.tex"
        main_tex.write_text(r"\documentclass{article}\begin{document}\end{document}")
        
        # 创建次要文件（不包含documentclass）
        sec_tex = temp_dir / "section1.tex"
        sec_tex.write_text(r"\section{Test}")
        
        result = find_main_tex_file(temp_dir)
        assert result == main_tex
    
    def test_find_main_tex_fallback_to_first(self, temp_dir):
        """测试当没有documentclass时返回第一个tex文件"""
        # 创建多个都不包含documentclass的文件
        tex1 = temp_dir / "file1.tex"
        tex1.write_text(r"\section{First}")
        
        tex2 = temp_dir / "file2.tex"
        tex2.write_text(r"\section{Second}")
        
        result = find_main_tex_file(temp_dir)
        # 应该返回其中一个（通常是字母顺序第一个）
        assert result.name in ['file1.tex', 'file2.tex']
        assert result.exists()
    
    def test_find_main_tex_no_tex_files(self, temp_dir):
        """测试目录中没有tex文件时抛出异常"""
        # 创建非tex文件
        (temp_dir / "readme.txt").write_text("No tex files here")
        
        with pytest.raises(FileNotFoundError, match="未找到tex文件"):
            find_main_tex_file(temp_dir)
    
    def test_find_main_tex_with_encoding_error(self, temp_dir):
        """测试处理编码错误的tex文件"""
        # 创建主文件
        main_tex = temp_dir / "main.tex"
        main_tex.write_text(r"\documentclass{article}")
        
        # 创建有编码问题的文件
        bad_tex = temp_dir / "bad.tex"
        bad_tex.write_bytes(b"\xff\xfe\x00\x00invalid")  # 无效编码
        
        # 应该找到正常的主文件
        result = find_main_tex_file(temp_dir)
        assert result == main_tex
    
    def test_find_main_tex_prefers_main_over_rebuttal(self, temp_dir):
        """测试优先选择main.tex而不是rebuttal.tex"""
        # 创建主文件和回应文件，都包含documentclass
        main_tex = temp_dir / "main.tex"
        main_tex.write_text(r"\documentclass{article}\begin{document}Main\end{document}")
        
        rebuttal_tex = temp_dir / "rebuttal.tex" 
        rebuttal_tex.write_text(r"\documentclass{article}\begin{document}Rebuttal\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == main_tex
    
    def test_find_main_tex_prefers_conference_over_template(self, temp_dir):
        """测试优先选择具体会议模板而不是通用模板"""
        # 创建通用模板和具体会议模板
        template_tex = temp_dir / "template.tex"
        template_tex.write_text(r"\documentclass{article}\begin{document}Template\end{document}")
        
        conference_tex = temp_dir / "neurips_2024.tex"
        conference_tex.write_text(r"\documentclass{article}\begin{document}NeurIPS\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == conference_tex
    
    def test_find_main_tex_prefers_conference_over_supply(self, temp_dir):
        """测试优先选择会议模板而不是supply文件"""
        supply_tex = temp_dir / "supply.tex"
        supply_tex.write_text(r"\documentclass{article}\begin{document}Supply\end{document}")
        
        conference_tex = temp_dir / "iclr2025_conference.tex" 
        conference_tex.write_text(r"\documentclass{article}\begin{document}ICLR\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == conference_tex
    
    def test_find_main_tex_prefers_main_over_anon(self, temp_dir):
        """测试优先选择main.tex而不是匿名版本"""
        main_tex = temp_dir / "main.tex"
        main_tex.write_text(r"\documentclass{article}\begin{document}Main\end{document}")
        
        anon_tex = temp_dir / "main_anon.tex"
        anon_tex.write_text(r"\documentclass{article}\begin{document}Anonymous\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == main_tex
    
    def test_find_main_tex_arxiv_id_priority(self, temp_dir):
        """测试数字开头的文件（ArXiv ID）具有较高优先级"""
        # 创建普通文件
        generic_tex = temp_dir / "document.tex"
        generic_tex.write_text(r"\documentclass{article}\begin{document}Generic\end{document}")
        
        # 创建ArXiv ID文件
        arxiv_tex = temp_dir / "2024.12345.tex"
        arxiv_tex.write_text(r"\documentclass{article}\begin{document}ArXiv\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == arxiv_tex
    
    def test_find_main_tex_smart_main_rules(self, temp_dir):
        """测试智能main文件规则"""
        # 创建以_开头的main文件（优先级较低）
        underscore_main = temp_dir / "_main.tex"
        underscore_main.write_text(r"\documentclass{article}\begin{document}Underscore Main\end{document}")
        
        # 创建包含main但不以_开头的文件（优先级较高）
        smart_main = temp_dir / "00_main.tex"
        smart_main.write_text(r"\documentclass{article}\begin{document}Smart Main\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == smart_main
    
    def test_find_main_tex_excludes_supplement_files(self, temp_dir):
        """测试排除补充材料文件"""
        # 创建补充材料文件
        suppl_tex = temp_dir / "supplement.tex"
        suppl_tex.write_text(r"\documentclass{article}\begin{document}Supplement\end{document}")
        
        # 创建普通文件
        normal_tex = temp_dir / "paper.tex"
        normal_tex.write_text(r"\documentclass{article}\begin{document}Paper\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == normal_tex
    
    def test_find_main_tex_shortest_name_tiebreaker(self, temp_dir):
        """测试相同优先级时选择最短文件名"""
        # 创建两个相同优先级的文件，但长度不同
        long_tex = temp_dir / "very_long_filename.tex"
        long_tex.write_text(r"\documentclass{article}\begin{document}Long\end{document}")
        
        short_tex = temp_dir / "short.tex"
        short_tex.write_text(r"\documentclass{article}\begin{document}Short\end{document}")
        
        result = find_main_tex_file(temp_dir)
        assert result == short_tex


class TestShouldTranslateFile:
    """测试文件是否需要翻译的判断"""
    
    def test_should_translate_tex_files(self):
        """测试tex文件应该被翻译"""
        assert should_translate_file("document.tex") == True
        assert should_translate_file("MAIN.TEX") == True
        assert should_translate_file("file.Tex") == True
    
    def test_should_not_translate_other_files(self):
        """测试非tex文件不应该被翻译"""
        assert should_translate_file("readme.txt") == False
        assert should_translate_file("image.png") == False
        assert should_translate_file("script.py") == False
        assert should_translate_file("data.json") == False
        assert should_translate_file("document.pdf") == False


class TestCleanupTempFiles:
    """测试临时文件清理功能"""
    
    def test_cleanup_temp_files_removes_latex_files(self, temp_dir):
        """测试清理LaTeX临时文件"""
        # 创建各种临时文件
        temp_extensions = ['.aux', '.log', '.out', '.bbl', '.blg', '.toc']
        temp_files = []
        
        for ext in temp_extensions:
            temp_file = temp_dir / f"document{ext}"
            temp_file.write_text("temp content")
            temp_files.append(temp_file)
        
        # 创建应该保留的文件
        keep_file = temp_dir / "document.tex"
        keep_file.write_text("keep this")
        
        cleanup_temp_files(temp_dir)
        
        # 检查临时文件被删除
        for temp_file in temp_files:
            assert not temp_file.exists()
        
        # 检查应该保留的文件还在
        assert keep_file.exists()
    
    def test_cleanup_with_no_cleanup_config(self, temp_dir):
        """测试当配置禁用清理时不删除文件"""
        from easyarxiv.config import update_config
        
        # 禁用清理
        update_config(cleanup_temp_files=False)
        
        # 创建临时文件
        temp_file = temp_dir / "document.aux"
        temp_file.write_text("temp content")
        
        cleanup_temp_files(temp_dir)
        
        # 文件应该仍然存在
        assert temp_file.exists()
    
    def test_cleanup_handles_permission_errors(self, temp_dir):
        """测试处理权限错误"""
        temp_file = temp_dir / "document.aux"
        temp_file.write_text("temp content")
        
        # 模拟权限错误
        with patch.object(Path, 'unlink', side_effect=PermissionError("Permission denied")):
            # 不应该抛出异常
            cleanup_temp_files(temp_dir)


class TestAddCjkSupport:
    """测试添加CJK支持功能"""
    
    def test_add_cjk_to_simple_document(self, temp_dir):
        """测试为简单文档添加CJK支持"""
        tex_file = temp_dir / "simple.tex"
        content = r"""
\documentclass{article}
\begin{document}
Hello World
\end{document}
"""
        tex_file.write_text(content.strip())
        
        add_cjk_support(tex_file)

        result = tex_file.read_text()
        assert r'\usepackage{CJKutf8}' in result or r'\\usepackage{CJKutf8}' in result
        assert r'\begin{CJK}{UTF8}{gbsn}' in result
        assert r'\end{CJK}' in result
    
    def test_add_cjk_already_exists(self, temp_dir):
        """测试文件已包含CJK支持时不重复添加"""
        tex_file = temp_dir / "with_cjk.tex"
        content = r"""
\documentclass{article}
\usepackage{CJKutf8}
\begin{document}
\begin{CJK}{UTF8}{gbsn}
Hello World
\end{CJK}
\end{document}
"""
        tex_file.write_text(content.strip())
        original_content = tex_file.read_text()
        
        add_cjk_support(tex_file)
        
        # 内容应该没有变化
        assert tex_file.read_text() == original_content
    
    def test_add_cjk_with_existing_packages(self, temp_dir):
        """测试在有其他包的情况下添加CJK"""
        tex_file = temp_dir / "with_packages.tex"
        content = r"""
\documentclass{article}
\usepackage{amsmath}
\usepackage{graphicx}
\begin{document}
Content
\end{document}
"""
        tex_file.write_text(content.strip())
        
        add_cjk_support(tex_file)

        result = tex_file.read_text()
        # CJK包应该在其他包之后
        assert r'\usepackage{graphicx}' in result
        assert r'\usepackage{CJKutf8}' in result or r'\\usepackage{CJKutf8}' in result
        # 顺序检查
        graphicx_pos = result.find(r'\usepackage{graphicx}')
        cjk_pos = result.find(r'\usepackage{CJKutf8}')
        assert graphicx_pos < cjk_pos


class TestHasChineseCharacters:
    """测试中文字符检测功能"""
    
    def test_has_chinese_characters_positive(self):
        """测试包含中文字符的情况"""
        assert has_chinese_characters("这是中文") == True
        assert has_chinese_characters("Hello 世界") == True
        assert has_chinese_characters("测试Test混合") == True
        assert has_chinese_characters("中") == True
    
    def test_has_chinese_characters_negative(self):
        """测试不包含中文字符的情况"""
        assert has_chinese_characters("Hello World") == False
        assert has_chinese_characters("123456") == False
        assert has_chinese_characters("!@#$%^&*()") == False
        assert has_chinese_characters("") == False
        assert has_chinese_characters("   ") == False
    
    def test_has_chinese_characters_edge_cases(self):
        """测试边界情况"""
        # 日文假名（不在中文范围内）
        assert has_chinese_characters("こんにちは") == False
        # 韩文（不在中文范围内）  
        assert has_chinese_characters("안녕하세요") == False
        # 特殊字符
        assert has_chinese_characters("α β γ") == False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
