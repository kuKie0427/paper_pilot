#!/bin/bash

# Paper-Pilot Docker 环境设置脚本

set -e

echo "🐳 开始设置 Paper-Pilot Docker 环境..."

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，请先安装 Docker"
    echo "访问: https://www.docker.com/get-started"
    exit 1
fi

# 检查 Docker Compose 是否安装
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose 未安装，请先安装 Docker Compose"
    exit 1
fi

echo "✅ Docker 环境检查通过"

# 启动 PostgreSQL 容器
echo "🚀 启动 PostgreSQL 数据库容器..."
docker-compose up -d db

# 等待数据库启动
echo "⏳ 等待数据库启动..."
sleep 5

# 检查数据库是否就绪
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if docker-compose exec -T db pg_isready -U postgres &> /dev/null; then
        echo "✅ 数据库已就绪！"
        break
    fi
    attempt=$((attempt + 1))
    echo "等待中... ($attempt/$max_attempts)"
    sleep 1
done

if [ $attempt -eq $max_attempts ]; then
    echo "❌ 数据库启动超时"
    exit 1
fi

# 创建 pgvector 扩展
echo "📦 安装 pgvector 扩展..."
docker-compose exec -T db psql -U postgres -d paper_pilot -c "CREATE EXTENSION IF NOT EXISTS vector;" || true

echo ""
echo "✅ Docker 环境设置完成！"
echo ""
echo "数据库信息:"
echo "  主机: localhost"
echo "  端口: 5432"
echo "  数据库: paper_pilot"
echo "  用户: postgres"
echo "  密码: postgres"
echo ""
echo "下一步："
echo "1. 运行 'python scripts/init_db.py' 初始化数据库表"
echo "2. 运行 'python main.py' 启动 API 服务器"
echo "3. 运行 'streamlit run frontend/app.py' 启动前端界面"
echo ""
echo "停止数据库: docker-compose down"
echo "查看日志: docker-compose logs -f db"

