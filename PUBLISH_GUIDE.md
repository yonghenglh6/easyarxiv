# EasyArxiv 发布指南

## 📦 项目结构

```
easyarxiv/
├── LICENSE                 # MIT 许可证
├── MANIFEST.in            # 包含额外文件的配置
├── README.md              # 项目说明文档
├── pyproject.toml         # 现代 Python 包配置（推荐）
├── setup.py               # 传统包配置（兼容性）
├── requirements.txt       # 依赖列表
├── PUBLISH_GUIDE.md       # 本文件
├── easyarxiv/             # 主包目录
│   ├── __init__.py        # 包初始化文件
│   ├── core.py            # 核心流水线类
│   ├── downloader.py      # ArXiv 下载器
│   ├── translator.py      # LaTeX 翻译器
│   ├── compiler.py        # PDF 编译器
│   ├── utils.py           # 工具函数
│   ├── cli.py             # 命令行接口
│   └── translate_utils.py # 翻译工具（原始）
├── tests/                 # 测试目录
│   └── test_import.py     # 导入测试
├── examples/              # 示例代码
│   └── basic_usage.py     # 基本使用示例
├── scripts/               # 脚本目录
│   ├── build_and_publish.sh  # 构建发布脚本
│   └── setup_dev.sh       # 开发环境设置
└── docs/                  # 文档目录（待添加）
```

## 🚀 发布准备步骤

### 1. 环境准备

```bash
# 安装构建工具
pip install build twine

# 或者使用开发环境设置脚本
./scripts/setup_dev.sh
```

### 2. 代码检查

```bash
# 检查包配置
python setup.py check

# 代码风格检查（可选）
flake8 easyarxiv/

# 代码格式化（可选）
black easyarxiv/
```

### 3. 构建包

```bash
# 使用构建脚本（推荐）
./scripts/build_and_publish.sh

# 或者手动构建
python -m build
```

### 4. 测试包

```bash
# 检查构建的包
twine check dist/*

# 本地安装测试
pip install dist/easyarxiv-*.whl

# 测试命令行工具
easyarxiv --help
```

### 5. 发布到 PyPI

```bash
# 发布到测试环境（推荐先测试）
twine upload --repository testpypi dist/*

# 发布到生产环境
twine upload dist/*
```

## 🔧 发布前检查清单

- [ ] 更新版本号（`easyarxiv/__init__.py` 和 `pyproject.toml`）
- [ ] 更新 `CHANGELOG.md`（如果有）
- [ ] 确保所有测试通过
- [ ] 更新 `README.md` 中的使用示例
- [ ] 检查依赖列表是否正确
- [ ] 验证包可以正确安装和导入
- [ ] 测试命令行工具功能
- [ ] 检查许可证信息
- [ ] 更新项目 URL（GitHub 等）

## 📋 当前状态

### ✅ 已完成
- [x] 基本项目结构
- [x] 核心功能模块化
- [x] 命令行接口
- [x] 包配置文件
- [x] 基本文档
- [x] 许可证
- [x] 构建脚本

### ⏳ 待完成
- [ ] 修复模块导入问题
- [ ] 完善测试用例
- [ ] 添加类型提示
- [ ] 完善错误处理
- [ ] 添加更多示例
- [ ] 创建详细文档

## 🐛 已知问题

1. **模块导入问题**: 当前 `__init__.py` 中的相对导入需要修复
2. **依赖问题**: 需要确保 `translate_utils.py` 正确导入
3. **测试覆盖**: 需要添加更多测试用例

## 🔨 修复建议

### 修复导入问题

1. 重构 `translator.py` 以正确导入 `translate_utils`
2. 更新 `__init__.py` 中的导入语句
3. 确保所有模块可以独立导入

### 改进建议

1. 添加类型提示以提高代码质量
2. 使用 dataclass 或 pydantic 管理配置
3. 添加更完善的日志系统
4. 实现配置文件支持

## 📞 联系信息

- 项目维护者: EasyArxiv Team
- 邮箱: contact@easyarxiv.com  
- 项目地址: https://github.com/easyarxiv/easyarxiv

---

**注意**: 在正式发布前，请确保完成所有待完成项目并解决已知问题。
