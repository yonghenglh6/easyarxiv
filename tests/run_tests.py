#!/usr/bin/env python3
"""
测试运行脚本 - 运行所有测试并生成报告
"""

import sys
import subprocess
import os
from pathlib import Path


def run_tests():
    """运行所有测试"""
    # 切换到项目根目录
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    
    print("="*60)
    print("EasyArxiv 测试套件")
    print("="*60)
    
    # 检查pytest是否安装
    try:
        import pytest
        print(f"✅ pytest版本: {pytest.__version__}")
    except ImportError:
        print("❌ pytest未安装，请运行: pip install pytest")
        return 1
    
    # 运行测试的命令
    test_commands = [
        # 基本测试
        ["python", "-m", "pytest", "tests/test_import.py", "-v"],
        ["python", "-m", "pytest", "tests/test_config.py", "-v"],
        ["python", "-m", "pytest", "tests/test_utils.py", "-v"],
        
        # 模块测试
        ["python", "-m", "pytest", "tests/test_downloader.py", "-v"],
        ["python", "-m", "pytest", "tests/test_translator.py", "-v"],
        ["python", "-m", "pytest", "tests/test_compiler.py", "-v"],
        ["python", "-m", "pytest", "tests/test_core.py", "-v"],
        ["python", "-m", "pytest", "tests/test_cli.py", "-v"],
        
        # 完整测试套件
        ["python", "-m", "pytest", "tests/", "-v", "--tb=short"]
    ]
    
    print("\n📋 开始运行测试...")
    
    # 运行每个测试命令
    total_passed = 0
    total_failed = 0
    
    for i, cmd in enumerate(test_commands[:-1]):  # 除了最后一个完整测试
        print(f"\n🧪 运行测试 {i+1}/{len(test_commands)-1}: {' '.join(cmd[3:])}")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=project_root)
            if result.returncode == 0:
                print("✅ 通过")
                # 简单统计通过的测试
                if "passed" in result.stdout:
                    passed = result.stdout.count(" PASSED")
                    total_passed += passed
            else:
                print("❌ 失败")
                if "failed" in result.stdout:
                    failed = result.stdout.count(" FAILED")
                    total_failed += failed
                if result.stdout:
                    print("输出:", result.stdout[-200:])  # 只显示最后200字符
                if result.stderr:
                    print("错误:", result.stderr[-200:])
        except Exception as e:
            print(f"❌ 运行测试时出错: {e}")
            total_failed += 1
    
    # 运行完整测试套件
    print(f"\n🎯 运行完整测试套件...")
    try:
        final_cmd = test_commands[-1]
        result = subprocess.run(final_cmd, cwd=project_root)
        
        print("\n" + "="*60)
        print("测试总结")
        print("="*60)
        
        if result.returncode == 0:
            print("🎉 所有测试通过！")
            return 0
        else:
            print("❌ 部分测试失败")
            return 1
            
    except Exception as e:
        print(f"❌ 运行完整测试时出错: {e}")
        return 1


def run_quick_tests():
    """运行快速测试（只测试导入和基本功能）"""
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    
    print("🚀 运行快速测试...")
    
    quick_commands = [
        ["python", "-m", "pytest", "tests/test_import.py", "-v"],
        ["python", "-m", "pytest", "tests/test_config.py", "-v"],
        ["python", "-m", "pytest", "tests/test_utils.py::TestFindMainTexFile", "-v"],
    ]
    
    for cmd in quick_commands:
        print(f"运行: {' '.join(cmd[3:])}")
        result = subprocess.run(cmd, cwd=project_root)
        if result.returncode != 0:
            print("❌ 快速测试失败")
            return 1
    
    print("✅ 快速测试通过")
    return 0


def run_coverage_tests():
    """运行带覆盖率的测试"""
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    
    print("📊 运行覆盖率测试...")
    
    try:
        # 检查pytest-cov是否安装
        import pytest_cov
        print(f"✅ pytest-cov可用")
    except ImportError:
        print("⚠️  pytest-cov未安装，运行: pip install pytest-cov")
        print("继续运行普通测试...")
        return run_tests()
    
    # 运行带覆盖率的测试
    cmd = [
        "python", "-m", "pytest", 
        "tests/", 
        "--cov=easyarxiv", 
        "--cov-report=html", 
        "--cov-report=term-missing",
        "-v"
    ]
    
    result = subprocess.run(cmd, cwd=project_root)
    
    if result.returncode == 0:
        print("\n📈 覆盖率报告已生成在 htmlcov/ 目录")
        return 0
    else:
        return 1


def main():
    """主函数"""
    if len(sys.argv) > 1:
        if sys.argv[1] == "quick":
            return run_quick_tests()
        elif sys.argv[1] == "coverage":
            return run_coverage_tests()
        elif sys.argv[1] == "--help":
            print("用法:")
            print("  python run_tests.py         # 运行完整测试")
            print("  python run_tests.py quick   # 运行快速测试")
            print("  python run_tests.py coverage # 运行覆盖率测试")
            return 0
    
    return run_tests()


if __name__ == "__main__":
    sys.exit(main())
