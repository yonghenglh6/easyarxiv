#!/bin/bash
# EasyArxiv 开发环境设置脚本

set -e

echo "🔧 设置 EasyArxiv 开发环境..."

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🚀 激活虚拟环境..."
source venv/bin/activate

# 升级pip
echo "⬆️ 升级pip..."
pip install --upgrade pip

# 安装开发依赖
echo "📦 安装开发依赖..."
pip install -r requirements.txt
pip install build twine pytest pytest-cov black flake8 mypy

# 以开发模式安装包
echo "🔧 以开发模式安装包..."
pip install -e .

echo ""
echo "✅ 开发环境设置完成！"
echo ""
echo "要激活虚拟环境，请运行："
echo "  source venv/bin/activate"
echo ""
echo "要运行测试，请运行："
echo "  pytest"
echo ""
echo "要格式化代码，请运行："
echo "  black easyarxiv/"
echo ""
echo "要检查代码风格，请运行："
echo "  flake8 easyarxiv/"


