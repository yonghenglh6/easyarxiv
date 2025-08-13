"""
pytest配置文件和测试辅助工具
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock


@pytest.fixture
def temp_dir():
    """创建临时目录的fixture"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def sample_tex_content():
    """示例LaTeX内容"""
    return r"""
\documentclass{article}
\usepackage{amsmath}

\begin{document}

\title{A Sample Paper}
\author{Test Author}
\maketitle

\section{Introduction}
This is a sample introduction. We discuss various topics here.

\section{Methods}
Our methodology includes several steps:
\begin{enumerate}
\item First step
\item Second step  
\item Third step
\end{enumerate}

\section{Results}
The results show that $f(x) = x^2$ is a quadratic function.

\section{Conclusion}
In conclusion, this paper demonstrates important findings.

\end{document}
"""


@pytest.fixture
def sample_tex_file(temp_dir, sample_tex_content):
    """创建示例tex文件"""
    tex_file = temp_dir / "sample.tex"
    tex_file.write_text(sample_tex_content, encoding='utf-8')
    return tex_file


@pytest.fixture
def sample_main_tex_content():
    """包含documentclass的主tex文件内容"""
    return r"""
\documentclass[12pt]{article}
\usepackage{amsmath}
\usepackage{graphicx}

\begin{document}

\title{Main Document}
\author{Main Author}
\maketitle

\input{section1}
\input{section2}

\end{document}
"""


@pytest.fixture
def sample_secondary_tex_content():
    """不包含documentclass的次要tex文件内容"""
    return r"""
\section{Secondary Section}
This is content from a secondary file.

\subsection{Subsection}
Some subsection content here.
"""


@pytest.fixture
def multi_tex_directory(temp_dir):
    """创建包含多个tex文件的目录"""
    # 主文件
    main_tex = temp_dir / "main.tex"
    main_tex.write_text(r"""
\documentclass{article}
\begin{document}
\title{Main Document}
\input{section1}
\end{document}
""", encoding='utf-8')
    
    # 次要文件
    sec_tex = temp_dir / "section1.tex"
    sec_tex.write_text(r"""
\section{Section One}
Content of section one.
""", encoding='utf-8')
    
    # 另一个文件（没有documentclass）
    other_tex = temp_dir / "other.tex"
    other_tex.write_text(r"""
\section{Other Section}
Other content.
""", encoding='utf-8')
    
    # 非tex文件
    readme = temp_dir / "README.md"
    readme.write_text("# Sample Project", encoding='utf-8')
    
    image = temp_dir / "image.png"
    image.write_bytes(b"fake image data")
    
    return temp_dir


@pytest.fixture
def mock_query_v2():
    """模拟agi_utils.query_v2的响应"""
    mock = Mock()
    mock.chat.return_value = '''```json
{
  "translated_text": "\\section{介绍}\\n这是一个示例介绍。我们在这里讨论各种主题。"
}
```'''
    return mock


@pytest.fixture
def sample_config_data():
    """示例配置数据"""
    return {
        'workers': 8,
        'download_dir': './test_downloads',
        'log_level': 20,
        'cleanup_temp_files': False,
        'keep_source': True
    }


@pytest.fixture(autouse=True)
def setup_test_environment(temp_dir, monkeypatch):
    """为每个测试设置干净的环境"""
    # 更改到临时目录
    monkeypatch.chdir(temp_dir)
    
    # 重置配置为默认值
    from easyarxiv.config import DEFAULT_CONFIG, EasyArxivConfig
    original_config = DEFAULT_CONFIG.__dict__.copy()
    yield
    # 测试后恢复配置
    for key, value in original_config.items():
        setattr(DEFAULT_CONFIG, key, value)
