# EasyArxiv

[![PyPI version](https://badge.fury.io/py/easyarxiv.svg)](https://badge.fury.io/py/easyarxiv)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**EasyArxiv** 是一个面向论文全流程的工具集：以 arXiv ID 为入口，下载源码与原始 PDF，缓存与管理工作区，支持翻译、编译、结构化解析（可选 LLM）、以及将整篇论文转换为 Markdown。

## ✨ 主要功能

- 下载与缓存：基于 `EasyArxivPaper` 自动下载源码与原始 PDF，并缓存于工作区
- 主文件发现：启发式定位 `main.tex`
- 翻译：翻译 `.tex` 并保留 LaTeX 结构，自动注入 CJK 支持，编译中文 PDF
- 简单结构化：从 arXiv API 与源码启发式抽取题目、摘要、作者等
- 精细结构化（可选 LLM）：用大模型抽取“自有概念”并映射至固定概念集（title/abstract/introduction/...），无法映射的保留在 `extra`
- TeX → Markdown：将单个 `.tex` 或整篇（递归解析 `\input`/`\include`）转换为 Markdown 合并输出
- CLI 流水线：兼容原有“下载→翻译→编译中文 PDF”的一键流程

## 🚀 快速开始

### 安装

```bash
pip install easyarxiv
```

### 命令行使用（子命令式）

```bash
# 下载并缓存源与原始PDF
easyarxiv ensure_assets 2308.02324 -d ./outputs

# 获取原始PDF路径
easyarxiv original_pdf 2308.02324

# 翻译为中文并编译PDF
easyarxiv translate_to_cn 2308.02324 -o paper_cn.pdf

# 整篇转换为Markdown（递归 \input/\include）
easyarxiv to_markdown 2308.02324 --out merged.md

# 结构化解析（默认启用LLM，可用 --no-llm 关闭）
easyarxiv parse_structure 2308.02324
easyarxiv parse_structure 2308.02324 --no-llm

# 查看所有选项
easyarxiv --help
```

### Python API 使用

- 高阶对象：`EasyArxivPaper`

```python
from easyarxiv.paper import EasyArxivPaper

paper = EasyArxivPaper(arxiv_id="2308.02324", cache_dir="./outputs")

# 1) 下载与缓存：源码 + 原始PDF
paper.ensure_assets()
print("original:", paper.get_original_pdf())

# 2) 简单结构化：arXiv API + 源码启发式
meta = paper.get_metadata_simple()

# 3) TeX→Markdown：单文件或整篇（递归 \input/\include 合并）
md_all = paper.to_markdown()

# 4) 精细结构化：LLM 抽取自有概念 + 映射固定概念
structure = paper.parse_structure_fine(use_llm=True)

# 5) 中文 PDF（可选）
pdf_cn = paper.get_translated_pdf()
```

- 兼容旧流程：`EasyArxivProcessor`

```python
from easyarxiv import EasyArxivProcessor

processor = EasyArxivProcessor()
result = processor.process_arxiv("2308.02324")
print(result["pdf_path"])  # 中文PDF
```

## 📦 安装要求

- Python 3.7+
- pdflatex（或 xelatex，推荐）
- 网络连接（用于下载 arXiv 论文）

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
1. 下载论文源码到 `./outputs/2308.02324/source/`
2. 翻译 LaTeX 文件到 `./outputs/2308.02324/source_cn/`
3. 自动注入 CJK/xeCJK 支持并编译
4. 输出中文 PDF 至 `./outputs/2308.02324/2308.02324_cn.pdf`（或 `artifacts/`）

### 2. 自定义配置

```bash
easyarxiv 2308.02324 \
  --output "我的论文.pdf" \
  --download-dir ./outputs \
  --workers 4 \
  --keep-source \
  --no-cleanup
```

### 3. 评估与分析（示例脚本）

提供脚本 `examples/evaluate_ids.py` 用于批量评估结构化命中率与 Markdown 覆盖比例。

```bash
python examples/evaluate_ids.py 2505.09738 2501.05032 2506.09968 2503.10696 2505.15656 --cache_dir ./outputs
# 关闭 LLM：
python examples/evaluate_ids.py 2505.09738 ... --cache_dir ./outputs --no-llm
```

## ⚙️ 配置选项

### 命令行参数（简表）

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `arxiv_id` | ArXiv 论文ID | 必需 |
| `-o, --output` | 输出 PDF 文件名 | `{arxiv_id}_cn.pdf` |
| `-d, --download-dir` | 输出/缓存根目录 | `./outputs` |
| `-w, --workers` | 并发线程数 | 16 |
| `--no-cleanup` | 不清理临时文件 | False |
| `--keep-source` | 保留源码目录 | False |

### 环境变量

```bash
# OpenAI（翻译器，可选）
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"   # 可选
export OPENAI_MODEL="gpt-4o-mini"                    # 可选

# agi_utils（结构化解析用大模型，可选）
export AGI_UTILS_API_KEY="..."                        # 如果你的 query_v2 需要
export AGI_UTILS_MODEL="..."                          # 可选
```

## 🔧 高级功能

### 1. 分步处理

```python
from easyarxiv import download_paper, translate_directory, compile_pdf
from easyarxiv.utils import find_main_tex_file, add_cjk_support

src_dir = download_paper("2308.02324")
from pathlib import Path
paper_root = Path("./outputs/2308.02324")
dst_dir = paper_root / "source_cn"
translate_directory(src_dir, dst_dir)
main_tex = find_main_tex_file(dst_dir)
add_cjk_support(main_tex)
pdf_path = compile_pdf(main_tex, "2308.02324_cn.pdf")
```

### 2. 本地文件处理

```bash
# 使用 CLI 处理本地 LaTeX 项目（见 --local 选项）
easyarxiv --local ./my_paper -o my_translated_paper.pdf
```

## 🐛 故障排除

### 常见问题

1. **编译失败**: 确保安装了完整的 LaTeX 发行版；优先使用 `xelatex` 更好地支持中文
2. **翻译失败**: 检查 OpenAI API 配置；没有配置时会回退为“直传”
3. **下载失败**: 检查网络与 ArXiv ID；多次重试可能需要清理缓存

### 调试模式

```bash
# 保留所有临时文件以便调试
easyarxiv 2308.02324 --keep-source --no-cleanup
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

**EasyArxiv** - 让学术论文翻译与结构化处理更简单！


