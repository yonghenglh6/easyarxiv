"""
测试downloader模块的功能
"""

import io
import pytest
import tarfile
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import requests

from easyarxiv.downloader import ArxivDownloader, download_paper
from easyarxiv.exceptions import DownloadError


class TestArxivDownloader:
    """测试ArxivDownloader类"""
    
    def test_downloader_initialization(self):
        """测试下载器初始化"""
        downloader = ArxivDownloader()
        assert downloader.base_url == "https://arxiv.org/src"
        assert hasattr(downloader, 'config')
    
    @patch('requests.get')
    def test_download_source_success(self, mock_get, temp_dir):
        """测试成功下载源码"""
        # 创建模拟的tar.gz数据
        tar_path = temp_dir / "test.tar.gz"
        
        # 创建一个真实的tar.gz文件用于测试
        test_content_dir = temp_dir / "test_content"
        test_content_dir.mkdir()
        test_file = test_content_dir / "test.tex"
        test_file.write_text(r"\documentclass{article}\begin{document}\end{document}")
        
        with tarfile.open(tar_path, 'w:gz') as tar:
            tar.add(test_file, arcname="test.tex")
        
        tar_data = tar_path.read_bytes()
        
        # 模拟requests响应
        mock_response = Mock()
        mock_response.content = tar_data
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        # 设置下载目录
        downloader = ArxivDownloader()
        downloader.config.download_dir = temp_dir / "downloads"
        
        # 执行下载
        result = downloader.download("2308.02324")
        
        # 验证结果
        assert result.exists()
        assert result.is_dir()
        assert (result / "test.tex").exists()
        
        # 验证API调用
        mock_get.assert_called_once_with("https://arxiv.org/src/2308.02324")
    
    @patch('requests.get')
    def test_download_source_http_error(self, mock_get):
        """测试HTTP错误处理"""
        # 模拟HTTP错误
        mock_get.side_effect = requests.exceptions.HTTPError("404 Not Found")
        
        downloader = ArxivDownloader()
        
        with pytest.raises(DownloadError, match="下载论文 2308.02324 失败"):
            downloader.download("2308.02324")
    
    @patch('requests.get')
    def test_download_source_invalid_tar(self, mock_get, temp_dir):
        """测试无效tar文件处理"""
        # 模拟返回无效的tar数据
        mock_response = Mock()
        mock_response.content = b"invalid tar data"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        downloader = ArxivDownloader()
        downloader.config.download_dir = temp_dir / "downloads"
        
        with pytest.raises(DownloadError, match="下载论文 test_paper 失败"):
            downloader.download("test_paper")
    
    def test_download_source_data_processing(self, temp_dir):
        """测试_download_source方法"""
        downloader = ArxivDownloader()
        
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.content = b"test data"
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            result = downloader._download_source("test_id")
            
            assert result == b"test data"
            mock_get.assert_called_once_with("https://arxiv.org/src/test_id")
    
    def test_extract_source_creates_directory(self, temp_dir):
        """测试解压功能创建目录"""
        # 创建测试tar.gz文件
        source_dir = temp_dir / "source"
        source_dir.mkdir()
        test_file = source_dir / "test.tex"
        test_file.write_text("test content")
        
        tar_path = temp_dir / "test.tar.gz"
        with tarfile.open(tar_path, 'w:gz') as tar:
            tar.add(test_file, arcname="test.tex")
        
        tar_data = tar_path.read_bytes()
        
        # 测试解压
        downloader = ArxivDownloader()
        downloader.config.download_dir = temp_dir / "downloads"
        
        result = downloader._extract_source("test_paper", tar_data)
        
        assert result.exists()
        assert result.is_dir()
        assert (result / "test.tex").exists()
        assert (result / "test.tex").read_text() == "test content"
    
    def test_extract_source_cleans_existing_directory(self, temp_dir):
        """测试解压时清理已存在的目录"""
        downloads_dir = temp_dir / "downloads"
        downloads_dir.mkdir()
        
        # 创建已存在的目录
        existing_dir = downloads_dir / "test_paper"
        existing_dir.mkdir()
        old_file = existing_dir / "old.txt"
        old_file.write_text("old content")
        
        # 创建新的tar数据
        tar_path = temp_dir / "test.tar.gz"
        with tarfile.open(tar_path, 'w:gz') as tar:
            info = tarfile.TarInfo(name="new.tex")
            info.size = len(b"new content")
            tar.addfile(info, fileobj=io.BytesIO(b"new content"))
        
        tar_data = tar_path.read_bytes()
        
        # 执行解压
        downloader = ArxivDownloader()
        downloader.config.download_dir = downloads_dir
        
        result = downloader._extract_source("test_paper", tar_data)
        
        # 验证旧文件被清理，新文件存在
        assert not old_file.exists()
        assert (result / "new.tex").exists()
    
    def test_extract_source_removes_tar_file(self, temp_dir):
        """测试解压后删除tar文件"""
        # 创建测试tar.gz文件
        tar_path = temp_dir / "test.tar.gz"
        with tarfile.open(tar_path, 'w:gz') as tar:
            info = tarfile.TarInfo(name="test.tex")
            info.size = len(b"content")
            tar.addfile(info, fileobj=io.BytesIO(b"content"))
        
        tar_data = tar_path.read_bytes()
        
        downloader = ArxivDownloader()
        downloader.config.download_dir = temp_dir / "downloads"
        
        # 确保下载目录存在
        downloader.config.download_dir.mkdir()
        
        result = downloader._extract_source("test_paper", tar_data)
        
        # 验证tar文件被删除
        expected_tar_path = downloader.config.download_dir / "test_paper.tar.gz"
        assert not expected_tar_path.exists()


class TestDownloadPaperFunction:
    """测试download_paper便捷函数"""
    
    @patch.object(ArxivDownloader, 'download')
    def test_download_paper_function(self, mock_download):
        """测试便捷函数调用"""
        mock_download.return_value = Path("/fake/path")
        
        result = download_paper("2308.02324")
        
        assert result == Path("/fake/path")
        mock_download.assert_called_once_with("2308.02324")
    
    @patch.object(ArxivDownloader, 'download')
    def test_download_paper_function_with_error(self, mock_download):
        """测试便捷函数错误处理"""
        mock_download.side_effect = DownloadError("Test error")
        
        with pytest.raises(DownloadError, match="Test error"):
            download_paper("invalid_id")


class TestDownloaderIntegration:
    """测试下载器的集成功能"""
    
    def test_downloader_uses_config(self, temp_dir):
        """测试下载器使用配置"""
        from easyarxiv.config import update_config
        
        # 设置自定义下载目录
        custom_dir = temp_dir / "custom_downloads"
        update_config(download_dir=str(custom_dir))
        
        downloader = ArxivDownloader()
        assert str(downloader.config.download_dir) == str(custom_dir)
        
        # 恢复默认配置
        update_config(download_dir="./downloads")
    
    @patch('requests.get')
    def test_full_download_workflow(self, mock_get, temp_dir):
        """测试完整的下载工作流程"""
        # 创建真实的测试文件和tar数据
        test_dir = temp_dir / "test_content"
        test_dir.mkdir()
        
        # 创建多个测试文件
        files = {
            "main.tex": r"\documentclass{article}\begin{document}Main\end{document}",
            "section1.tex": r"\section{Section 1}",
            "image.png": "fake image data"
        }
        
        tar_path = temp_dir / "test.tar.gz"
        with tarfile.open(tar_path, 'w:gz') as tar:
            for filename, content in files.items():
                file_path = test_dir / filename
                if filename.endswith('.png'):
                    file_path.write_bytes(content.encode())
                else:
                    file_path.write_text(content)
                tar.add(file_path, arcname=filename)
        
        # 模拟HTTP响应
        mock_response = Mock()
        mock_response.content = tar_path.read_bytes()
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        # 设置下载器
        downloader = ArxivDownloader()
        downloader.config.download_dir = temp_dir / "downloads"
        
        # 执行下载
        result = downloader.download("2308.02324")
        
        # 验证所有文件都被正确提取
        for filename in files:
            assert (result / filename).exists()
        
        # 验证文件内容
        assert "documentclass" in (result / "main.tex").read_text()
        assert "Section 1" in (result / "section1.tex").read_text()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
