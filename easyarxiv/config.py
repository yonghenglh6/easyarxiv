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
    # 新的默认输出根目录
    base_output_dir: Path = Path("./outputs")
    # 兼容旧字段（将与 base_output_dir 保持一致）
    download_dir: Path = Path("./outputs")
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
        # 规范 Path 类型
        if isinstance(self.base_output_dir, str):
            self.base_output_dir = Path(self.base_output_dir)
        if isinstance(self.download_dir, str):
            self.download_dir = Path(self.download_dir)
        # 创建输出根目录与下载目录（兼容旧字段）
        self.base_output_dir.mkdir(parents=True, exist_ok=True)
        self.download_dir.mkdir(parents=True, exist_ok=True)


# 默认配置实例
DEFAULT_CONFIG = EasyArxivConfig()


def get_config() -> EasyArxivConfig:
    """获取当前配置"""
    return DEFAULT_CONFIG


def update_config(**kwargs) -> None:
    """更新配置"""
    global DEFAULT_CONFIG
    # 先标准化路径参数
    normalized = {}
    for key, value in kwargs.items():
        if not hasattr(DEFAULT_CONFIG, key):
            raise ValueError(f"未知配置项: {key}")
        if key in ('download_dir', 'base_output_dir') and isinstance(value, str):
            normalized[key] = Path(value)
        else:
            normalized[key] = value

    # 兼容性：若仅设置了 download_dir，则同步到 base_output_dir
    if 'download_dir' in normalized and 'base_output_dir' not in normalized:
        normalized['base_output_dir'] = normalized['download_dir']

    # 应用更新
    for key, value in normalized.items():
        setattr(DEFAULT_CONFIG, key, value)

    # 确保目录存在
    DEFAULT_CONFIG.base_output_dir.mkdir(parents=True, exist_ok=True)
