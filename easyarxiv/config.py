"""
EasyArxiv 配置管理模块
"""

import logging
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class EasyArxivConfig:
    """EasyArxiv配置类"""
    
    # 基础配置
    download_dir: Path = Path("./downloads")
    workers: int = 16
    log_level: int = logging.INFO
    
    # 翻译配置
    max_chunk_size: int = 30000
    translation_timeout: float = 30.0
    
    # 编译配置
    latex_engine: str = "pdflatex"
    latex_interaction: str = "nonstopmode"
    
    # 清理配置
    cleanup_temp_files: bool = True
    keep_source: bool = False
    
    def __post_init__(self):
        """初始化后处理"""
        # 确保download_dir是Path对象
        if isinstance(self.download_dir, str):
            self.download_dir = Path(self.download_dir)
        
        # 创建下载目录
        self.download_dir.mkdir(parents=True, exist_ok=True)


# 默认配置实例
DEFAULT_CONFIG = EasyArxivConfig()


def get_config() -> EasyArxivConfig:
    """获取当前配置"""
    return DEFAULT_CONFIG


def update_config(**kwargs) -> None:
    """更新配置"""
    global DEFAULT_CONFIG
    for key, value in kwargs.items():
        if hasattr(DEFAULT_CONFIG, key):
            setattr(DEFAULT_CONFIG, key, value)
        else:
            raise ValueError(f"未知配置项: {key}")
