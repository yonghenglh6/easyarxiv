"""
EasyArxiv 自定义异常模块
"""


class EasyArxivError(Exception):
    """EasyArxiv基础异常类"""
    pass


class DownloadError(EasyArxivError):
    """下载相关异常"""
    pass


class TranslationError(EasyArxivError):
    """翻译相关异常"""
    pass


class CompilationError(EasyArxivError):
    """编译相关异常"""
    pass


class FileNotFoundError(EasyArxivError):
    """文件未找到异常"""
    pass


class ConfigurationError(EasyArxivError):
    """配置相关异常"""
    pass
