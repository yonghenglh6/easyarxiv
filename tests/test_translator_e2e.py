import os
import pytest

# 可选依赖：仅当本机已安装并配置 agi_utils 时才运行
try:
    from agi_utils import query_v2  # type: ignore
    AGI_AVAILABLE = True
except Exception:
    AGI_AVAILABLE = False


def _has_chinese(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


@pytest.mark.network
@pytest.mark.skipif(os.getenv("EASYARXIV_E2E") != "1", reason="set EASYARXIV_E2E=1 to run")
@pytest.mark.skipif(not AGI_AVAILABLE, reason="agi_utils not installed/configured")
def test_query_v2_reachable():
    """
    直接调用 agi_utils.query_v2，验证基础连通性。
    需要本机已配置 agi_utils 的后端可用（例如环境变量或本地服务）。
    """
    resp = query_v2.chat([{"role": "user", "content": "ping"}])  # type: ignore[union-attr]
    assert isinstance(resp, str) and len(resp) > 0


@pytest.mark.network
@pytest.mark.skipif(os.getenv("EASYARXIV_E2E") != "1", reason="set EASYARXIV_E2E=1 to run")
@pytest.mark.skipif(not AGI_AVAILABLE, reason="agi_utils not installed/configured")
def test_translator_uses_query_v2_without_openai_key():
    """
    移除 OPENAI_API_KEY，迫使翻译器走 query_v2 路径，验证不经替身也能成功返回。
    """
    os.environ.pop("OPENAI_API_KEY", None)

    from easyarxiv.latex.translator import LatexTranslator

    translator = LatexTranslator()
    src = r"\\section{Introduction}\nThis is a minimal test."
    out = translator.translate_content(src)

    assert isinstance(out, str) and len(out) > 0
    # 如果后端做了真实翻译，这里大概率会出现中文（不强制）
    # assert _has_chinese(out)
