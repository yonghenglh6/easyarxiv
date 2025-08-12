"""
ArXiv 论文下载器模块
"""

import os
import shutil
import tarfile
import requests
from typing import Dict


def download_paper_source(paper_id: str, output_dir: str = './downloads') -> Dict:
    """
    从 ArXiv 下载论文源码
    
    Args:
        paper_id: 论文ID
        output_dir: 输出目录
        
    Returns:
        包含下载信息的字典
    """
    print("\n" + "="*60)
    print("步骤 1: 下载 ArXiv 论文源码")
    print("="*60)
    
    # 创建输出目录
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # 构建下载URL
    url = f'https://arxiv.org/src/{paper_id}'
    print(f"正在下载论文源码: {url}")
    
    try:
        # 下载tar.gz文件
        response = requests.get(url)
        if response.status_code != 200:
            raise Exception(f"Failed to download paper source {paper_id}, status code: {response.status_code}")
        
        # 保存tar.gz文件
        tar_path = os.path.join(output_dir, f'{paper_id}.tar.gz')
        with open(tar_path, 'wb') as f:
            f.write(response.content)
        
        print(f"下载完成: {tar_path} ({len(response.content)} bytes)")
        
        # 创建解压目录
        extract_dir = os.path.join(output_dir, paper_id)
        if os.path.exists(extract_dir):
            print(f"清理已存在的目录: {extract_dir}")
            shutil.rmtree(extract_dir)
        os.makedirs(extract_dir)
        
        # 解压tar.gz文件
        try:
            with tarfile.open(tar_path, 'r:gz') as tar:
                tar.extractall(path=extract_dir)
            print(f"成功解压到: {extract_dir}")
        except Exception as e:
            raise Exception(f"Failed to extract tar.gz file: {str(e)}")
        
        # 获取解压后的文件列表
        extracted_files = []
        for root, dirs, files in os.walk(extract_dir):
            for file in files:
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, extract_dir)
                extracted_files.append(relative_path)
        
        # 计算总文件大小
        total_size = 0
        for root, dirs, files in os.walk(extract_dir):
            for file in files:
                file_path = os.path.join(root, file)
                total_size += os.path.getsize(file_path)
        
        # 返回信息字典
        result = {
            'paper_id': paper_id,
            'src_path': extract_dir,
            'tar_path': tar_path,
            'tar_size': os.path.getsize(tar_path),
            'total_extracted_size': total_size,
            'extracted_files': extracted_files,
            'file_count': len(extracted_files)
        }
        
        print(f"解压完成: {len(extracted_files)} 个文件, 总大小: {total_size} bytes")
        
        # 删除tar.gz文件（节省空间）
        if os.path.exists(tar_path):
            os.remove(tar_path)
            print(f"已删除压缩文件: {tar_path}")
        
        return result
        
    except Exception as e:
        print(f"下载或解压失败: {e}")
        raise
