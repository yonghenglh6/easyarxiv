#!/usr/bin/env python3
"""
EasyArxiv 包安装脚本
"""

from setuptools import setup, find_packages
import os

# 读取版本号
def get_version():
    with open('easyarxiv/__init__.py', 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('__version__'):
                return line.split('=')[1].strip().strip('"').strip("'")
    return "0.1.0"

# 读取 README
def get_long_description():
    if os.path.exists('README.md'):
        with open('README.md', 'r', encoding='utf-8') as f:
            return f.read()
    return ""

# 读取依赖
def get_requirements():
    if os.path.exists('requirements.txt'):
        with open('requirements.txt', 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return [
        'requests>=2.25.0',
        'openai>=1.0.0',
        'pathlib',
        'argparse'
    ]

setup(
    name="easyarxiv",
    version=get_version(),
    author="EasyArxiv Team",
    author_email="contact@easyarxiv.com",
    description="简单易用的 ArXiv 论文翻译和处理工具",
    long_description=get_long_description(),
    long_description_content_type="text/markdown",
    url="https://github.com/easyarxiv/easyarxiv",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research", 
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering",
        "Topic :: Text Processing :: Linguistic",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.7",
    install_requires=get_requirements(),
    entry_points={
        'console_scripts': [
            'easyarxiv=easyarxiv.cli:main',
            'easyarxiv-download=easyarxiv.cli:download_main',
            'easyarxiv-translate=easyarxiv.cli:translate_main',
            'easyarxiv-compile=easyarxiv.cli:compile_main',
        ],
    },
    keywords=[
        "arxiv", "paper", "translation", "latex", "pdf", "academic", 
        "research", "chinese", "pipeline", "automation"
    ],
    project_urls={
        "Bug Reports": "https://github.com/easyarxiv/easyarxiv/issues",
        "Source": "https://github.com/easyarxiv/easyarxiv",
        "Documentation": "https://easyarxiv.readthedocs.io/",
    },
    include_package_data=True,
    zip_safe=False,
)
