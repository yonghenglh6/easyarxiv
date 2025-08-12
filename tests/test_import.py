"""
测试包的基本导入功能
"""

import pytest


def test_import_main_package():
    """测试主包导入"""
    import easyarxiv
    assert easyarxiv.__version__ == "0.1.0"


def test_import_core_classes():
    """测试核心类导入"""
    from easyarxiv import ArxivPipeline, LocalPipeline
    
    # 测试类可以实例化
    arxiv_pipeline = ArxivPipeline()
    assert arxiv_pipeline is not None
    
    local_pipeline = LocalPipeline()
    assert local_pipeline is not None


def test_import_functions():
    """测试功能函数导入"""
    from easyarxiv import (
        translate_tex_content,
        should_translate_file,
        download_paper_source,
        compile_pdf_document,
        add_cjk_support,
        cleanup_temp_files
    )
    
    # 验证函数存在
    assert callable(translate_tex_content)
    assert callable(should_translate_file)
    assert callable(download_paper_source)
    assert callable(compile_pdf_document)
    assert callable(add_cjk_support)
    assert callable(cleanup_temp_files)


def test_cli_import():
    """测试命令行接口导入"""
    from easyarxiv import cli
    assert hasattr(cli, 'main')
    assert callable(cli.main)


if __name__ == "__main__":
    pytest.main([__file__])
