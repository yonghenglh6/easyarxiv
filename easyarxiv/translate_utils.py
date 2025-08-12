import json
import re
import asyncio
import concurrent.futures
import os
from datetime import datetime
from typing import Optional, List
from agi_utils import query_v2


def save_response_debug(response: str, tex_content: str, error_msg: str = ""):
    """
    保存调试响应到文件
    """
    try:
        # 确保debug目录存在
        debug_dir = "debug_responses"
        os.makedirs(debug_dir, exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{debug_dir}/response_{timestamp}.txt"
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=== 调试信息 ===\n")
            f.write(f"时间: {datetime.now()}\n")
            f.write(f"错误信息: {error_msg}\n\n")
            
            f.write("=== 原始输入 ===\n")
            f.write(tex_content)
            f.write("\n\n")
            
            f.write("=== 原始响应 ===\n")
            f.write(response)
            f.write("\n\n")
            
            f.write("=== 响应长度和类型 ===\n")
            f.write(f"长度: {len(response)}\n")
            f.write(f"类型: {type(response)}\n")
            f.write(f"前100字符: {repr(response[:100])}\n")
            f.write(f"后100字符: {repr(response[-100:])}\n")
        
        print(f"调试信息已保存到: {filename}")
        return filename
    except Exception as e:
        print(f"保存调试信息失败: {e}")
        return None


def translate_tex_content(tex_content: str, debug: bool = False) -> str:
    """
    将tex内容翻译成中文，保持原格式和专业术语
    """
    # 如果内容为空或只有空白字符，直接返回
    if not tex_content.strip():
        return tex_content
    
    # 构建翻译提示（更严谨与专业）
    prompt = """你是一名精通 LaTeX 与学术写作的专业译者。请将下面的 LaTeX 片段译为中文，严格遵循以下规则：
1. 语法与结构绝不改动：所有 LaTeX 命令、环境、可选参数与宏名保持不变（如 \\section, \\subsection, \\emph, \\textbf, \\cite, \\ref, \\label, \\begin...\\end, \\includegraphics 等）。不要增删或更换命令、环境或其参数的括号形式与顺序。
2. 数学内容完全保留：$...$, \\( ... \\), \\[ ... \\] 以及 equation/align 等数学环境中的内容一律不改动（包括变量名、英文字母、符号与公式内注释）。
3. 不要翻译或改动以下内容：
   - 引用/标签/参考的参数，如 \\cite{...}、\\ref{...}、\\label{...} 内的内容
   - 文件、URL、路径与图形选项，及命令的可选参数 [ ... ]
   - 代码或等宽文本：\\verb|...|、\\texttt{...}、\\url{...}、\\path{...}
   - 代码类环境：verbatim、lstlisting、minted、algorithm/algorithmic 等
   - 以 % 开头的注释行
4. 专有名词与标识符保持英文：模型/算法/数据集/库（如 BERT、GPT、ResNet、Transformer 等）、变量名、函数名、超参数符号、论文缩写、BibTeX 键名均保持英文不变。
5. 翻译范围：将除上述第 2–4 条之外的所有英语自然语言内容译为中文，包括标题、正文段落、图表标题/注释、脚注与说明文字等。禁止输出未翻译的英语句段。
6. 排版与空白：严格保留原有换行、空行、缩进与空白；不新增或删除空行；不改动标点与空格位置；不要更改 LaTeX 特殊字符（# $ % & ~ _ ^ \\ { }）的转义。
7. 文风要求：使用正式、准确、学术化中文；术语前后一致；避免口语化，表述简练通顺。
8. 仅输出结果：只输出一个 ```json``` 代码块，键名为 "translated_text"，其值为完整译文字符串。不要在代码块外输出任何多余文字。

原文内容：
!{tex_content}!

请按以下 JSON 格式返回：
```json
{{
  "translated_text": "翻译后的内容"
}}
```""".replace("!{tex_content}!", tex_content)

    try:
        messages = [{'role': 'user', 'content': prompt}]
        response = query_v2.chat(messages)
        
        if debug:
            print(f"原始响应: {response[:200]}...")
        
        # 尝试从响应中提取JSON
        translated_text = extract_translation_from_response(response)
        
        if translated_text is None:
            error_msg = "无法从响应中提取翻译结果"
            print(f"警告：{error_msg}")
            
            # 保存调试信息
            debug_file = save_response_debug(response, tex_content, error_msg)
            print(f"原始响应已保存到调试文件：{debug_file}")
            
            return tex_content
        
        if debug:
            print(f"提取的翻译: {translated_text[:200]}...")
            
        return translated_text
        
    except Exception as e:
        error_msg = f"翻译出错：{e}"
        print(error_msg)
        
        # 如果有响应，也保存调试信息
        if 'response' in locals():
            debug_file = save_response_debug(response, tex_content, error_msg)
            print(f"错误响应已保存到调试文件：{debug_file}")
        
        return tex_content


def extract_translation_from_response(response: str) -> Optional[str]:
    """
    从大语言模型的响应中提取翻译结果
    """
    # 首先尝试从```json```代码块中提取
    json_pattern = r'```json\s*\n(.*?)\n```'
    match = re.search(json_pattern, response, re.DOTALL)
    
    if not match:
        # 尝试更宽松的模式，包括没有换行的情况
        json_pattern = r'```json\s*(.*?)```'
        match = re.search(json_pattern, response, re.DOTALL)
    
    if match:
        json_content = match.group(1).strip()
        try:
            result = json.loads(json_content)
            if 'translated_text' in result:
                return result['translated_text']
        except json.JSONDecodeError:
            pass
    
    # 如果没有找到代码块，尝试查找任何JSON对象
    json_pattern = r'\{[^{}]*"translated_text"[^{}]*\}'
    matches = re.findall(json_pattern, response, re.DOTALL)
    
    for match in matches:
        try:
            result = json.loads(match)
            if 'translated_text' in result:
                return result['translated_text']
        except json.JSONDecodeError:
            continue
    
    # 尝试更宽松的JSON匹配
    json_pattern = r'\{.*?"translated_text".*?\}'
    matches = re.findall(json_pattern, response, re.DOTALL)
    
    for match in matches:
        try:
            result = json.loads(match)
            if 'translated_text' in result:
                return result['translated_text']
        except json.JSONDecodeError:
            continue
    
    # 最后尝试直接解析整个响应为JSON
    try:
        result = json.loads(response)
        if 'translated_text' in result:
            return result['translated_text']
    except json.JSONDecodeError:
        pass
    
    return None


def should_translate_file(filename: str) -> bool:
    """
    判断文件是否需要翻译
    """
    return filename.lower().endswith('.tex')


def split_tex_content(content: str, max_chunk_size: int = 30000) -> list:
    """
    将大的tex文件内容分割成小块，以避免超过模型的输入限制
    按段落和章节分割
    """
    if len(content) <= max_chunk_size:
        return [content]
    
    # 按章节分割
    sections = re.split(r'(\\(?:section|subsection|subsubsection|chapter|part)\{[^}]*\})', content)
    
    chunks = []
    current_chunk = ""
    
    for section in sections:
        if len(current_chunk + section) <= max_chunk_size:
            current_chunk += section
        else:
            if current_chunk:
                chunks.append(current_chunk)
            current_chunk = section
    
    if current_chunk:
        chunks.append(current_chunk)
    
    # 如果还是有过大的块，按段落进一步分割
    final_chunks = []
    for chunk in chunks:
        if len(chunk) <= max_chunk_size:
            final_chunks.append(chunk)
        else:
            # 按段落分割
            paragraphs = chunk.split('\n\n')
            temp_chunk = ""
            for para in paragraphs:
                if len(temp_chunk + para + '\n\n') <= max_chunk_size:
                    temp_chunk += para + '\n\n'
                else:
                    if temp_chunk:
                        final_chunks.append(temp_chunk.rstrip())
                    temp_chunk = para + '\n\n'
            if temp_chunk:
                final_chunks.append(temp_chunk.rstrip())
    
    return final_chunks


def translate_chunk_worker(chunk: str, chunk_index: int) -> tuple:
    """
    翻译单个块的工作函数，用于并行处理
    """
    try:
        translated = translate_tex_content(chunk)
        return chunk_index, translated, None
    except Exception as e:
        return chunk_index, chunk, str(e)


def translate_tex_content_parallel(tex_content: str, max_workers: int = 16, debug: bool = False) -> str:
    """
    并行翻译tex内容，支持多个块同时翻译
    """
    if not tex_content.strip():
        return tex_content
    
    # 分割内容
    chunks = split_tex_content(tex_content)
    
    if len(chunks) == 1:
        # 如果只有一个块，直接翻译
        return translate_tex_content(chunks[0], debug)
    
    if debug:
        print(f"使用并行翻译：{len(chunks)} 个块，最多 {max_workers} 个并发")
    
    # 使用线程池并行翻译
    translated_chunks = [None] * len(chunks)
    errors = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有翻译任务
        future_to_index = {
            executor.submit(translate_chunk_worker, chunk, i): i 
            for i, chunk in enumerate(chunks)
        }
        
        # 收集结果
        for future in concurrent.futures.as_completed(future_to_index):
            chunk_index, result, error = future.result()
            
            if error:
                errors.append(f"块 {chunk_index + 1} 翻译出错：{error}")
                if debug:
                    print(f"块 {chunk_index + 1} 翻译失败，使用原文")
            else:
                if debug:
                    print(f"块 {chunk_index + 1} 翻译完成")
            
            translated_chunks[chunk_index] = result
    
    if errors and debug:
        for error in errors:
            print(error)
    
    # 合并翻译结果
    return ''.join(translated_chunks)
