"""
EasyArxiv 翻译模块
"""

import re
import os
import json
import shutil
import logging
from pathlib import Path
import importlib
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

# 可选依赖：OpenAI 官方SDK（优先使用）与 agi_utils 兼容支持
try:
    from openai import OpenAI  # type: ignore
    _OPENAI_AVAILABLE = True
except ImportError:
    OpenAI = None  # type: ignore
    _OPENAI_AVAILABLE = False

# 可选依赖：在缺少 agi_utils 时优雅降级为直传
try:
    from agi_utils import query_v2 as _local_query_v2  # type: ignore
except ImportError:  # noqa: BLE001 - 兼容多种导入失败场景
    _local_query_v2 = None  # type: ignore


def _get_query_v2():
    """Resolve query_v2 dynamically, honoring patches on easyarxiv.translator.

    Tests patch `easyarxiv.translator.query_v2`; to keep that working after the
    package re-structure, we attempt to fetch it from there first.
    """
    try:
        shim = importlib.import_module("easyarxiv.translator")
        q = getattr(shim, "query_v2", None)
        return q or _local_query_v2
    except Exception:  # pragma: no cover - best effort
        return _local_query_v2

from easyarxiv.config import get_config
from easyarxiv.utils import should_translate_file
from easyarxiv.exceptions import TranslationError


logger = logging.getLogger('easyarxiv.translator')


class LatexTranslator:
    """LaTeX翻译器"""
    
    def __init__(self):
        self.config = get_config()
    
    def translate_content(self, tex_content: str) -> str:
        """
        翻译LaTeX内容
        
        Args:
            tex_content: 要翻译的LaTeX内容
            
        Returns:
            翻译后的内容
        """
        if not tex_content.strip():
            return tex_content
        
        # 优先使用 OpenAI 官方 SDK，其次 agi_utils；都不可用则直传
        prompt = self._build_translation_prompt(tex_content)

        # # 1) OpenAI 官方 SDK
        # if _OPENAI_AVAILABLE:
        #     try:
        #         client = OpenAI(
        #             base_url=os.getenv("OPENAI_BASE_URL", None) or None,
        #         )
        #         model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        #         messages = [
        #             {"role": "system", "content": "You are a LaTeX translation assistant."},
        #             {"role": "user", "content": prompt},
        #         ]
        #         resp = client.chat.completions.create(
        #             model=model,
        #             messages=messages,
        #             temperature=0.2,
        #         )
        #         content = resp.choices[0].message.content or ""
        #         translated_text = self._extract_translation(content)
        #         if translated_text:
        #             return translated_text
        #         logger.warning("OpenAI 返回无法解析为JSON，回退为原文")
        #     except Exception as e:  # noqa: BLE001
        #         logger.warning(f"OpenAI 翻译失败，尝试其他后端: {e}")

        # 2) agi_utils 后端（动态解析，便于测试 patch）
        _qv2 = _get_query_v2()
        if _qv2 is not None:
            try:
                messages = [{'role': 'user', 'content': prompt}]
                response = _qv2.chat(messages)  # type: ignore[union-attr]
                translated_text = self._extract_translation(response)
                if translated_text:
                    return translated_text
                logger.warning("agi_utils 返回无法解析为JSON，回退为原文")
            except Exception as e:  # noqa: BLE001
                logger.warning(f"agi_utils 翻译失败: {e}")

        # 3) 无可用后端：直传
        logger.debug("未检测到可用翻译后端或解析失败，跳过翻译并返回原文")
        return tex_content
    
    def _build_translation_prompt(self, tex_content: str) -> str:
        """构建翻译提示"""
        return f"""你是LaTeX论文翻译专家。请将以下LaTeX内容翻译为中文，严格遵循：
1. 保持所有LaTeX命令、环境、数学公式不变
2. 只翻译自然语言文本内容 
3. 保持原有格式和结构
4. 专业术语保持英文
5. 返回JSON格式: {{"translated_text": "翻译结果"}}

内容：
{tex_content}
"""
    
    def _extract_translation(self, response: str) -> Optional[str]:
        """从AI响应中提取翻译结果"""
        patterns = [
            r'```json\s*\n(.*?)\n```',
            r'```json\s*(.*?)```',
            r'\{[^{}]*"translated_text"[^{}]*\}',
            r'\{.*?"translated_text".*?\}'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, response, re.DOTALL)
            for match in matches:
                try:
                    result = json.loads(match.strip())
                    if 'translated_text' in result:
                        return result['translated_text']
                except json.JSONDecodeError:
                    continue
        
        # 最后尝试解析整个响应
        try:
            result = json.loads(response)
            if 'translated_text' in result:
                return result['translated_text']
        except json.JSONDecodeError:
            pass
        
        return None


class DirectoryTranslator:
    """目录翻译器"""
    
    def __init__(self):
        self.config = get_config()
        self.latex_translator = LatexTranslator()
    
    def translate(self, input_dir: Path, output_dir: Path) -> None:
        """
        翻译整个目录
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
        """
        logger.info(f"开始翻译目录: {input_dir} -> {output_dir}")
        
        # 清理并创建输出目录
        if output_dir.exists():
            shutil.rmtree(output_dir)
        output_dir.mkdir(parents=True)
        
        # 收集所有文件
        tasks = self._collect_tasks(input_dir, output_dir)
        
        logger.info(f"找到 {len(tasks)} 个文件需要处理")
        
        # 并发处理文件
        with ThreadPoolExecutor(max_workers=self.config.workers) as executor:
            futures = [executor.submit(self._process_file, task) for task in tasks]
            
            completed = 0
            for future in as_completed(futures):
                try:
                    future.result()  # 获取结果，如有异常会抛出
                    completed += 1
                    if completed % 10 == 0:  # 每处理10个文件输出一次进度
                        logger.info(f"已处理 {completed}/{len(tasks)} 个文件")
                except Exception as e:
                    logger.error(f"处理文件时出错: {e}")
        
        logger.info(f"目录翻译完成，共处理 {len(tasks)} 个文件")
    
    def _collect_tasks(self, input_dir: Path, output_dir: Path) -> list:
        """收集需要处理的文件任务"""
        tasks = []
        
        for file_path in input_dir.rglob('*'):
            if file_path.is_file():
                rel_path = file_path.relative_to(input_dir)
                dst_path = output_dir / rel_path
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                
                need_translate = should_translate_file(file_path.name)
                tasks.append((file_path, dst_path, need_translate))
        
        return tasks
    
    def _process_file(self, task):
        """处理单个文件（翻译或复制）"""
        src_path, dst_path, need_translate = task
        
        try:
            if need_translate:
                logger.debug(f"翻译文件: {src_path.name}")
                content = src_path.read_text(encoding='utf-8')
                translated = self.latex_translator.translate_content(content)
                dst_path.write_text(translated, encoding='utf-8')
            else:
                logger.debug(f"复制文件: {src_path.name}")
                shutil.copy2(src_path, dst_path)
        except (OSError, Exception) as e:
            logger.error(f"处理文件 {src_path} 失败: {e}")
            # 如果翻译失败，至少复制原文件
            if need_translate:
                try:
                    shutil.copy2(src_path, dst_path)
                    logger.info(f"翻译失败，已复制原文件: {src_path.name}")
                except (OSError, Exception) as copy_error:
                    logger.error(f"复制原文件也失败: {copy_error}")
            raise


# 便捷函数

def translate_directory(input_dir: Path, output_dir: Path) -> None:
    """
    翻译目录的便捷函数
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录
    """
    translator = DirectoryTranslator()
    translator.translate(input_dir, output_dir)


def translate_text(tex_content: str) -> str:
    """
    翻译文本的便捷函数
    
    Args:
        tex_content: 要翻译的LaTeX内容
        
    Returns:
        翻译后的内容
    """
    translator = LatexTranslator()
    return translator.translate_content(tex_content)
