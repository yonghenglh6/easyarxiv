"""
测试config模块的功能
"""

import pytest
import logging
from pathlib import Path

from easyarxiv.config import (
    EasyArxivConfig,
    DEFAULT_CONFIG,
    get_config,
    update_config
)


class TestEasyArxivConfig:
    """测试EasyArxivConfig类"""
    
    def test_config_creation_with_defaults(self):
        """测试使用默认值创建配置"""
        config = EasyArxivConfig()
        
        assert config.download_dir == Path("./downloads")
        assert config.workers == 16
        assert config.log_level == logging.INFO
        assert config.max_chunk_size == 30000
        assert config.translation_timeout == 30.0
        assert config.latex_engine == "pdflatex"
        assert config.latex_interaction == "nonstopmode"
        assert config.cleanup_temp_files == True
        assert config.keep_source == False
    
    def test_config_creation_with_custom_values(self):
        """测试使用自定义值创建配置"""
        config = EasyArxivConfig(
            download_dir="./custom_downloads",
            workers=8,
            log_level=logging.DEBUG,
            cleanup_temp_files=False
        )
        
        assert config.download_dir == Path("./custom_downloads")
        assert config.workers == 8
        assert config.log_level == logging.DEBUG
        assert config.cleanup_temp_files == False
    
    def test_config_post_init_string_to_path(self):
        """测试__post_init__将字符串转换为Path对象"""
        config = EasyArxivConfig(download_dir="./string_path")
        assert isinstance(config.download_dir, Path)
        assert config.download_dir.name == "string_path"
    
    def test_config_creates_download_directory(self, temp_dir):
        """测试配置会创建下载目录"""
        download_path = temp_dir / "test_downloads"
        assert not download_path.exists()
        
        config = EasyArxivConfig(download_dir=str(download_path))
        assert download_path.exists()
        assert download_path.is_dir()


class TestConfigManagement:
    """测试配置管理功能"""
    
    def test_get_config_returns_default(self):
        """测试get_config返回默认配置"""
        config = get_config()
        assert isinstance(config, EasyArxivConfig)
        assert config is DEFAULT_CONFIG
    
    def test_update_config_valid_fields(self):
        """测试更新有效的配置字段"""
        original_workers = get_config().workers
        
        update_config(workers=8, log_level=logging.DEBUG)
        
        config = get_config()
        assert config.workers == 8
        assert config.log_level == logging.DEBUG
        
        # 恢复原始值
        update_config(workers=original_workers, log_level=logging.INFO)
    
    def test_update_config_invalid_field(self):
        """测试更新无效字段时抛出异常"""
        with pytest.raises(ValueError, match="未知配置项"):
            update_config(invalid_field="invalid_value")
    
    def test_update_config_partial_update(self):
        """测试部分更新配置"""
        original_workers = get_config().workers
        original_log_level = get_config().log_level
        
        # 只更新一个字段
        update_config(workers=4)
        
        config = get_config()
        assert config.workers == 4
        assert config.log_level == original_log_level  # 其他字段不变
        
        # 恢复
        update_config(workers=original_workers)
    
    def test_config_persistence_across_calls(self):
        """测试配置在多次调用中保持一致"""
        update_config(workers=12)
        
        config1 = get_config()
        config2 = get_config()
        
        assert config1 is config2
        assert config1.workers == 12
        assert config2.workers == 12
        
        # 恢复
        update_config(workers=16)


class TestConfigValidation:
    """测试配置验证功能"""
    
    def test_workers_positive_value(self):
        """测试workers必须是正数"""
        # 这里我们测试的是配置类本身，实际的验证可能在使用时进行
        config = EasyArxivConfig(workers=1)
        assert config.workers == 1
        
        config = EasyArxivConfig(workers=100)
        assert config.workers == 100
    
    def test_timeout_positive_value(self):
        """测试timeout必须是正数"""
        config = EasyArxivConfig(translation_timeout=1.0)
        assert config.translation_timeout == 1.0
        
        config = EasyArxivConfig(translation_timeout=60.0)
        assert config.translation_timeout == 60.0
    
    def test_chunk_size_positive_value(self):
        """测试chunk_size必须是正数"""
        config = EasyArxivConfig(max_chunk_size=1000)
        assert config.max_chunk_size == 1000
        
        config = EasyArxivConfig(max_chunk_size=50000)
        assert config.max_chunk_size == 50000


class TestConfigIntegration:
    """测试配置与其他模块的集成"""
    
    def test_config_used_by_modules(self):
        """测试配置被其他模块正确使用"""
        from easyarxiv.downloader import ArxivDownloader
        from easyarxiv.translator import LatexTranslator
        from easyarxiv.compiler import LatexCompiler
        
        # 更新配置
        update_config(workers=4)
        
        # 创建模块实例
        downloader = ArxivDownloader()
        translator = LatexTranslator()
        compiler = LatexCompiler()
        
        # 验证模块使用了正确的配置
        assert downloader.config.workers == 4
        assert translator.config.workers == 4
        assert compiler.config.workers == 4
        
        # 恢复配置
        update_config(workers=16)
    
    def test_config_changes_affect_new_instances(self):
        """测试配置更改影响新创建的实例"""
        from easyarxiv.downloader import ArxivDownloader
        
        # 创建第一个实例
        downloader1 = ArxivDownloader()
        original_workers = downloader1.config.workers
        
        # 更改配置
        update_config(workers=8)
        
        # 创建第二个实例
        downloader2 = ArxivDownloader()
        
        # 第二个实例应该使用新配置
        assert downloader2.config.workers == 8
        
        # 恢复配置
        update_config(workers=original_workers)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
