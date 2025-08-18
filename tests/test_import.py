"""
测试包的基本导入功能 - 更新为新的模块化架构
"""

import pytest


def test_import_main_package():
    """测试主包导入"""
    import easyarxiv
    assert easyarxiv.__version__ == "0.3.0"
    assert easyarxiv.__description__ == "极简 ArXiv 论文翻译和处理工具 - 模块化架构版本"


def test_import_core_classes():
    """测试核心类导入"""
    from easyarxiv import EasyArxivProcessor
    
    # 测试类可以实例化
    processor = EasyArxivProcessor()
    assert processor is not None
    assert hasattr(processor, 'process_arxiv')
    assert hasattr(processor, 'process_local')


def test_import_convenience_functions():
    """测试便捷函数导入"""
    from easyarxiv import process_arxiv_paper, process_local_directory
    
    assert callable(process_arxiv_paper)
    assert callable(process_local_directory)


def test_import_module_functions():
    """测试模块功能函数导入"""
    from easyarxiv import (
        download_paper,
        translate_text,
        translate_directory,
        compile_pdf,
        setup_logging,
        get_config,
        update_config
    )
    
    # 验证函数存在
    assert callable(download_paper)
    assert callable(translate_text)
    assert callable(translate_directory)
    assert callable(compile_pdf)
    assert callable(setup_logging)
    assert callable(get_config)
    assert callable(update_config)


def test_import_exceptions():
    """测试异常类导入"""
    from easyarxiv import (
        EasyArxivError,
        DownloadError,
        TranslationError,
        CompilationError,
        ConfigurationError
    )
    
    # 验证异常类存在且继承关系正确
    assert issubclass(DownloadError, EasyArxivError)
    assert issubclass(TranslationError, EasyArxivError)
    assert issubclass(CompilationError, EasyArxivError)
    assert issubclass(ConfigurationError, EasyArxivError)


def test_cli_import():
    """测试命令行接口导入"""
    from easyarxiv import cli
    assert hasattr(cli, 'main')
    assert callable(cli.main)


def test_individual_modules_import():
    """测试各个模块可以独立导入"""
    # 测试各个模块
    from easyarxiv import config
    from easyarxiv import utils
    from easyarxiv import downloader
    from easyarxiv import translator
    from easyarxiv import compiler
    from easyarxiv import core
    from easyarxiv import exceptions
    
    # 验证关键类存在
    assert hasattr(config, 'EasyArxivConfig')
    assert hasattr(downloader, 'ArxivDownloader')
    assert hasattr(translator, 'LatexTranslator')
    assert hasattr(compiler, 'LatexCompiler')
    assert hasattr(core, 'EasyArxivProcessor')


if __name__ == "__main__":
    pytest.main([__file__])


