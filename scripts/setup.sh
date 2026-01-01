#!/bin/bash

# Paper-Pilot 环境设置脚本

set -e

echo "🚀 开始设置 Paper-Pilot 环境..."

# 检查 Python 版本
echo "📋 检查 Python 版本..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python 版本: $python_version"

# 创建虚拟环境（如果不存在）
if [ ! -d ".venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv .venv
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source .venv/bin/activate

# 升级 pip
echo "⬆️  升级 pip..."
pip install --upgrade pip

# 安装项目依赖
echo "📥 安装项目依赖..."
pip install -e .

# 安装开发依赖（可选）
read -p "是否安装开发依赖？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "📥 安装开发依赖..."
    pip install -e ".[dev]"
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p data/papers
mkdir -p data/figures
mkdir -p data/tables
mkdir -p data/vectordb
mkdir -p logs

# 检查环境变量文件
if [ ! -f ".env" ]; then
    echo "⚠️  未找到 .env 文件"
    if [ -f ".env.example" ]; then
        echo "📋 从 .env.example 创建 .env 文件..."
        cp .env.example .env
        echo "请编辑 .env 文件并填入你的配置"
    else
        echo "⚠️  未找到 .env.example 文件"
    fi
fi

# 初始化数据库（可选）
read -p "是否初始化数据库？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🗄️  初始化数据库..."
    python scripts/init_db.py
fi

echo "✅ 环境设置完成！"
echo ""
echo "下一步："
echo "1. 编辑 .env 文件，填入你的配置"
echo "2. 运行 'python main.py' 启动 API 服务器"
echo "3. 运行 'streamlit run frontend/app.py' 启动前端界面"

