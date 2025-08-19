"""
EasyArxiv 编译模块
"""

import shutil
import logging
import subprocess
from pathlib import Path
from typing import Optional

from easyarxiv.config import get_config
from easyarxiv.exceptions import CompilationError


logger = logging.getLogger('easyarxiv.compiler')


class LatexCompiler:
    """LaTeX编译器"""
    
    def __init__(self):
        self.config = get_config()
    
    def compile(self, tex_file: Path, output_name: Optional[str] = None) -> Path:
        """
        编译LaTeX文件为PDF
        
        Args:
            tex_file: LaTeX文件路径
            output_name: 输出PDF文件名
            
        Returns:
            生成的PDF文件路径
            
        Raises:
            CompilationError: 编译失败时抛出
        """
        logger.info(f"开始编译PDF: {tex_file.name}")
        
        try:
            # 执行编译
            pdf_path = self._run_compilation(tex_file)
            
            # 重命名PDF（如果需要）
            if output_name:
                final_pdf = self._rename_pdf(pdf_path, output_name)
            else:
                final_pdf = pdf_path
            
            logger.info(f"PDF编译完成: {final_pdf}")
            return final_pdf
        except Exception as e:
            # 统一对外抛出 CompilationError，保留上下文
            raise CompilationError(f"编译 {tex_file.name} 失败: {e}") from e
    
    def _run_compilation(self, tex_file: Path) -> Path:
        """执行LaTeX编译（含文献处理与多次编译以稳定交叉引用）。"""
        tex_dir = tex_file.parent
        job_name = tex_file.stem

        def _run(cmd: list[str]) -> subprocess.CompletedProcess:
            logger.debug(f"执行编译命令: {' '.join(cmd)}")
            return subprocess.run(
                cmd,
                cwd=tex_dir,
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace'
            )

        def _run_latex_pass() -> subprocess.CompletedProcess:
            return _run([
                self.config.latex_engine,
                f"-interaction={self.config.latex_interaction}",
                tex_file.name,
            ])

        # 记录编译前的PDF文件，并确保输出 PDF 落到 outputs/<id>/ 根目录
        pdf_files_before = set(tex_dir.glob("*.pdf"))

        # 第一次 LaTeX 编译
        result = _run_latex_pass()
        self._check_compilation_result(result, tex_dir)

        # 判断是否需要文献处理（bibtex/biber）
        aux_path = tex_dir / f"{job_name}.aux"
        bcf_path = tex_dir / f"{job_name}.bcf"
        need_biber = bcf_path.exists()
        need_bibtex = False
        if aux_path.exists():
            try:
                aux_text = aux_path.read_text(encoding='utf-8', errors='ignore')
                if any(marker in aux_text for marker in ("\\citation", "\\bibdata", "\\bibstyle")):
                    need_bibtex = True
            except OSError:
                # 忽略读取失败，按无需 bibtex 处理
                pass

        # 若使用 biblatex 优先 biber；否则尝试 bibtex
        if need_biber:
            result = _run(["biber", job_name])
            self._check_compilation_result(result, tex_dir)
            # biber 后至少两次 LaTeX 以收敛交叉引用
            result = _run_latex_pass(); self._check_compilation_result(result, tex_dir)
            result = _run_latex_pass(); self._check_compilation_result(result, tex_dir)
        elif need_bibtex:
            result = _run(["bibtex", job_name])
            self._check_compilation_result(result, tex_dir)
            result = _run_latex_pass(); self._check_compilation_result(result, tex_dir)
            result = _run_latex_pass(); self._check_compilation_result(result, tex_dir)
        else:
            # 无文献，也再跑一遍以稳定目录/引用
            result = _run_latex_pass(); self._check_compilation_result(result, tex_dir)

        # 查找新生成的PDF文件
        pdf_files_after = set(tex_dir.glob("*.pdf"))
        new_pdf_files = pdf_files_after - pdf_files_before

        if new_pdf_files:
            return list(new_pdf_files)[0]
        if pdf_files_after:
            # 若没有新增但已有 PDF，选择与 job_name 匹配的优先
            for pdf in pdf_files_after:
                if pdf.stem == job_name:
                    return pdf
            return list(pdf_files_after)[0]
        raise CompilationError("未找到生成的PDF文件")
    
    def _check_compilation_result(self, result: subprocess.CompletedProcess, tex_dir: Path):
        """检查编译结果"""
        if result.stdout:
            logger.debug(f"LaTeX输出: {result.stdout}")
        
        if result.stderr:
            logger.warning(f"LaTeX警告/错误: {result.stderr}")
        
        # 即使返回码非0，也可能生成了PDF，所以不直接抛出异常
        if result.returncode != 0:
            logger.warning(f"LaTeX编译返回码: {result.returncode}")
    
    def _rename_pdf(self, pdf_path: Path, output_name: str) -> Path:
        """重命名PDF文件"""
        target_pdf = Path(output_name)
        
        # 如果不是绝对路径，则输出到 paper_root（source_cn 的上一级目录）
        if not target_pdf.is_absolute():
            paper_root = pdf_path.parent.parent if pdf_path.parent.name == 'source_cn' else Path.cwd()
            target_pdf = paper_root / target_pdf
        
        try:
            shutil.move(str(pdf_path), str(target_pdf))
            logger.debug(f"PDF已重命名为: {target_pdf}")
            return target_pdf
        except OSError as e:
            logger.warning(f"重命名PDF失败: {e}，保持原名: {pdf_path}")
            return pdf_path


# 便捷函数

def compile_pdf(tex_file: Path, output_name: Optional[str] = None) -> Path:
    """
    编译PDF的便捷函数
    
    Args:
        tex_file: LaTeX文件路径
        output_name: 输出PDF文件名
        
    Returns:
        生成的PDF文件路径
    """
    compiler = LatexCompiler()
    return compiler.compile(tex_file, output_name)
