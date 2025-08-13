# EasyArxiv

[![PyPI version](https://badge.fury.io/py/easyarxiv.svg)](https://badge.fury.io/py/easyarxiv)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**EasyArxiv** 是一个简单易用的 ArXiv 论文翻译和处理工具，可以从 ArXiv ID 开始，自动完成下载、翻译、编译的全流程，生成中文 PDF 文档。

## ✨ 主要功能

- 🔽 **自动下载**: 从 ArXiv ID 自动下载论文源码
- 🌐 **智能翻译**: 使用 AI 翻译 LaTeX 文件为中文，保持格式和专业术语
- 📝 **中文支持**: 自动添加 CJK 中文支持
- 📄 **PDF 生成**: 编译生成高质量的中文 PDF 文档
- 🔄 **完整流水线**: 一键完成所有处理步骤
- ⚡ **并发处理**: 支持多线程并发翻译

## 🚀 快速开始

### 安装

```bash
pip install easyarxiv
```

### 命令行使用

```bash
# 最简单的使用 - 只需要 ArXiv ID
easyarxiv 2308.02324

# 指定输出PDF名称
easyarxiv 2308.02324 --output paper.pdf

# 指定并发数和输出目录
easyarxiv 2308.02324 --workers 8 --output-dir ./translated

# 查看所有选项
easyarxiv --help
```

### Python API 使用

```python
from easyarxiv import ArxivPipeline

# 创建流水线实例
pipeline = ArxivPipeline(workers=8)

# 处理论文
result = pipeline.process("2308.02324")

if result['success']:
    print(f"生成的PDF: {result['pdf_path']}")
else:
    print(f"处理失败: {result['error']}")
```

## 📦 安装要求

- Python 3.7+
- pdflatex (用于编译 PDF)
- 网络连接 (用于下载 ArXiv 论文)

### 系统依赖

#### Ubuntu/Debian
```bash
sudo apt-get install texlive-latex-extra texlive-fonts-recommended texlive-lang-chinese
```

#### macOS
```bash
brew install --cask mactex
```

#### Windows
下载并安装 [MiKTeX](https://miktex.org/download) 或 [TeX Live](https://www.tug.org/texlive/)

## 💡 使用示例

### 1. 基本使用

```bash
# 处理论文 2308.02324
easyarxiv 2308.02324
```

这会：
1. 下载论文源码到 `./downloads/2308.02324/`
2. 翻译 LaTeX 文件到 `./2308.02324_translated/`
3. 添加中文支持
4. 编译生成 `2308.02324.pdf`

### 2. 自定义配置

```bash
easyarxiv 2308.02324 \
  --output "我的论文.pdf" \
  --download-dir ./papers \
  --output-dir ./chinese_papers \
  --workers 4 \
  --keep-source \
  --no-cleanup
```

### 3. Python API 高级使用

```python
from easyarxiv import ArxivPipeline, LocalPipeline

# ArXiv 流水线
arxiv_pipeline = ArxivPipeline(
    download_dir="./papers",
    workers=8,
    keep_source=True,
    cleanup=False
)

result = arxiv_pipeline.process(
    arxiv_id="2308.02324",
    output_pdf="translated_paper.pdf",
    output_dir="./translated"
)

# 本地文件流水线
local_pipeline = LocalPipeline(workers=4)
result = local_pipeline.process(
    input_dir="./my_paper",
    output_pdf="my_translated_paper.pdf"
)
```

## ⚙️ 配置选项

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `arxiv_id` | ArXiv 论文ID | 必需 |
| `--output, -o` | 输出PDF文件名 | `{arxiv_id}.pdf` |
| `--download-dir` | 下载目录 | `./downloads` |
| `--output-dir, -d` | 翻译输出目录 | `{arxiv_id}_translated` |
| `--workers, -w` | 并发线程数 | 16 |
| `--no-cleanup` | 不清理临时文件 | False |
| `--keep-source` | 保留源码目录 | False |
| `--force, -f` | 强制处理 | False |

### 环境变量

```bash
# OpenAI API 密钥（用于翻译）
export OPENAI_API_KEY="your-api-key"

# OpenAI API 基础URL（可选）
export OPENAI_BASE_URL="https://api.openai.com/v1"
```

## 🔧 高级功能

### 1. 分步处理

```python
from easyarxiv import download_paper_source, translate_directory, compile_pdf_document

# 步骤1: 下载
download_info = download_paper_source("2308.02324")

# 步骤2: 翻译
translate_directory(download_info['src_path'], "./translated")

# 步骤3: 编译
compile_pdf_document("./translated/main.tex", "paper.pdf")
```

### 2. 本地文件处理

```bash
# 使用专门的本地文件命令
easyarxiv-translate ./my_paper --output-dir ./translated
easyarxiv-compile ./translated/main.tex --output paper.pdf
```

## 🐛 故障排除

### 常见问题

1. **编译失败**: 确保安装了完整的 LaTeX 发行版
2. **翻译失败**: 检查 OpenAI API 密钥是否正确设置
3. **下载失败**: 检查网络连接和 ArXiv ID 是否正确

### 调试模式

```bash
# 保留所有临时文件以便调试
easyarxiv 2308.02324 --keep-source --no-cleanup --force
```

## 🤝 贡献

欢迎贡献代码！请查看 [贡献指南](CONTRIBUTING.md) 了解详情。

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [ArXiv](https://arxiv.org/) 提供优秀的学术论文平台
- [OpenAI](https://openai.com/) 提供强大的翻译 API
- LaTeX 社区提供完善的排版系统

## 📞 联系我们

- 项目主页: https://github.com/easyarxiv/easyarxiv
- 问题报告: https://github.com/easyarxiv/easyarxiv/issues
- 邮箱: contact@easyarxiv.com

---

**EasyArxiv** - 让学术论文翻译变得简单！

