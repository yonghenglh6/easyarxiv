#!/bin/bash
# EasyArxiv 构建和发布脚本

set -e  # 遇到错误立即退出

echo "🚀 开始构建 EasyArxiv 包..."

# 清理之前的构建文件
echo "🧹 清理旧的构建文件..."
rm -rf build/
rm -rf dist/
rm -rf *.egg-info/

# 检查包配置
echo "🔍 检查包配置..."
python setup.py check

# 构建源码包
echo "📦 构建源码包..."
python setup.py sdist

# 构建wheel包
echo "⚙️ 构建wheel包..."
python setup.py bdist_wheel

# 检查构建的包
echo "✅ 检查构建的包..."
twine check dist/*

echo "📋 构建完成的文件:"
ls -la dist/

echo ""
echo "🎉 构建完成！"
echo ""
echo "要发布到 PyPI，请运行："
echo "  # 测试环境"
echo "  twine upload --repository testpypi dist/*"
echo ""
echo "  # 生产环境"
echo "  twine upload dist/*"
echo ""
echo "要本地安装，请运行："
echo "  pip install dist/easyarxiv-*.whl"


