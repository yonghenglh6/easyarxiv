"""
EasyArxiv 下载模块
"""

import shutil
import tarfile
import logging
from pathlib import Path
from typing import Dict

import requests

from easyarxiv.config import get_config
from easyarxiv.exceptions import DownloadError


logger = logging.getLogger('easyarxiv.downloader')


class ArxivDownloader:
    """ArXiv论文下载器"""
    
    def __init__(self):
        self.config = get_config()
        self.base_url = "https://arxiv.org/src"
        self.pdf_base_url = "https://arxiv.org/pdf"
    
    def download(self, arxiv_id: str) -> Path:
        """
        下载并解压ArXiv论文源码
        
        Args:
            arxiv_id: ArXiv论文ID
            
        Returns:
            解压后的源码目录路径
            
        Raises:
            DownloadError: 下载失败时抛出
        """
        logger.info(f"开始下载论文 {arxiv_id}")
        
        try:
            # 下载tar.gz文件
            source_data = self._download_source(arxiv_id)
            # 保存并解压
            extract_dir = self._extract_source(arxiv_id, source_data)
            logger.info(f"论文源码已解压至 {extract_dir}")
            return extract_dir
        except Exception as e:
            # 向上抛更友好的 DownloadError，满足调用方与测试预期
            raise DownloadError(f"下载论文 {arxiv_id} 失败: {e}") from e

    # 新增：下载原始 PDF
    def download_pdf(self, arxiv_id: str, dest_path: Path | None = None) -> Path:
        """下载论文原始 PDF 到 `<base_output_dir>/<id>/original.pdf` 或指定路径。

        Args:
            arxiv_id: 论文 ID
            dest_path: 目标保存路径；不提供则保存为 `<base_output_dir>/<id>/original.pdf`

        Returns:
            保存后的 PDF 路径

        Raises:
            DownloadError: 下载失败
        """
        try:
            paper_root = self.config.base_output_dir / arxiv_id
            paper_root.mkdir(parents=True, exist_ok=True)
            target_path = dest_path or (paper_root / "original.pdf")

            url = f"{self.pdf_base_url}/{arxiv_id}.pdf"
            logger.info(f"下载原始PDF: {url}")
            resp = requests.get(url, stream=True, timeout=30)
            resp.raise_for_status()

            with open(target_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            logger.info(f"原始PDF已保存: {target_path}")
            return target_path
        except (requests.RequestException, OSError) as e:  # noqa: BLE001
            raise DownloadError(f"下载原始PDF失败: {e}") from e
    
    def _download_source(self, arxiv_id: str) -> bytes:
        """下载源码数据"""
        url = f'{self.base_url}/{arxiv_id}'
        logger.debug(f"下载URL: {url}")
        
        response = requests.get(url)
        response.raise_for_status()
        
        logger.debug(f"下载完成，大小: {len(response.content)} bytes")
        return response.content
    
    def _extract_source(self, arxiv_id: str, source_data: bytes) -> Path:
        """解压源码数据"""
        # 确保下载目录存在
        self.config.download_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存tar.gz文件到 <download_dir>/<id>/ （默认即 ./outputs/<id>/）
        paper_root = self.config.download_dir / arxiv_id
        # 若存在旧目录则整体清理，避免遗留
        if paper_root.exists():
            logger.debug(f"清理已存在的目录: {paper_root}")
            shutil.rmtree(paper_root)
        paper_root.mkdir(parents=True, exist_ok=True)
        tar_path = paper_root / f'{arxiv_id}.tar.gz'
        tar_path.write_bytes(source_data)
        
        # 创建解压目录：<download_dir>/<id>/source
        extract_dir = paper_root / 'source'
        extract_dir.mkdir()
        
        # 解压tar.gz文件
        try:
            with tarfile.open(tar_path, 'r:gz') as tar:
                # Python 3.12+ 推荐使用 filter，以避免目录穿越问题
                tar.extractall(path=extract_dir, filter="data")
        except (tarfile.TarError, OSError) as e:
            raise DownloadError(f"解压文件失败: {e}") from e
        finally:
            # 删除tar.gz文件（节省空间）
            if tar_path.exists():
                tar_path.unlink()
                logger.debug(f"已删除压缩文件: {tar_path}")
        
        return extract_dir


# 便捷函数

def download_paper(arxiv_id: str) -> Path:
    """
    下载ArXiv论文的便捷函数
    
    Args:
        arxiv_id: ArXiv论文ID
        
    Returns:
        解压后的源码目录路径
    """
    downloader = ArxivDownloader()
    return downloader.download(arxiv_id)


# 新增便捷函数：下载原始 PDF

def download_pdf(arxiv_id: str, dest_path: Path | None = None) -> Path:
    downloader = ArxivDownloader()
    return downloader.download_pdf(arxiv_id, dest_path)
