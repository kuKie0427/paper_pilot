# 部署指南

## 前置要求

1. **Python 3.13+**
2. **PostgreSQL 14+** (需要安装 pgvector 扩展)
3. **Ollama** (用于本地嵌入模型，可选)

## 安装步骤

### 1. 安装 PostgreSQL 和 pgvector

#### Ubuntu/Debian

```bash
# 安装 PostgreSQL
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib

# 安装 pgvector
sudo apt-get install postgresql-14-pgvector  # 根据 PostgreSQL 版本调整

# 或从源码编译
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector
make
sudo make install
```

#### macOS

```bash
brew install postgresql
brew install pgvector
```

### 2. 配置 PostgreSQL

```bash
# 创建数据库
sudo -u postgres psql
CREATE DATABASE paper_pilot;
CREATE USER paper_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE paper_pilot TO paper_user;
\c paper_pilot
CREATE EXTENSION vector;
\q
```

### 3. 安装 Ollama (可选)

```bash
# 下载并安装 Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 下载嵌入模型
ollama pull bge-m3:567m
```

### 4. 安装项目依赖

```bash
# 克隆项目
git clone <repository-url>
cd paper-pilot

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -e .
```

### 5. 配置环境变量

```bash
# 复制模板
cp .env.example .env

# 编辑配置
vim .env
```

### 6. 初始化数据库

```bash
python scripts/init_db.py
```

## 运行应用

### 开发模式

```bash
# 启动 API 服务器
python main.py --reload

# 启动前端（新终端）
streamlit run frontend/app.py
```

### 生产模式

#### 使用 Gunicorn + Uvicorn

```bash
pip install gunicorn

# 启动 API 服务器
gunicorn src.api.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

#### 使用 systemd (Linux)

创建 `/etc/systemd/system/paper-pilot.service`:

```ini
[Unit]
Description=Paper-Pilot API
After=network.target

[Service]
User=your_user
WorkingDirectory=/path/to/paper-pilot
Environment="PATH=/path/to/paper-pilot/.venv/bin"
ExecStart=/path/to/paper-pilot/.venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
sudo systemctl enable paper-pilot
sudo systemctl start paper-pilot
```

#### 使用 Docker (推荐)

创建 `Dockerfile`:

```dockerfile
FROM python:3.13-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY . .

# 安装 Python 依赖
RUN pip install --no-cache-dir -e .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["python", "main.py"]
```

创建 `docker-compose.yml`:

```yaml
version: '3.8'

services:
  db:
    image: pgvector/pgvector:pg14
    environment:
      POSTGRES_DB: paper_pilot
      POSTGRES_USER: paper_user
      POSTGRES_PASSWORD: your_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      PG_HOST: db
      PG_PORT: 5432
      PG_USER: paper_user
      PG_PASSWORD: your_password
      PG_DB: paper_pilot
    depends_on:
      - db

volumes:
  postgres_data:
```

启动:

```bash
docker-compose up -d
```

## 反向代理 (Nginx)

创建 `/etc/nginx/sites-available/paper-pilot`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

启用配置:

```bash
sudo ln -s /etc/nginx/sites-available/paper-pilot /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 监控和日志

### 日志位置

- API 日志: `logs/paper-pilot.log`
- 应用日志: 通过 loguru 配置

### 健康检查

```bash
curl http://localhost:8000/health
```

## 性能优化

1. **数据库连接池**: 配置 PostgreSQL 连接池
2. **缓存**: 添加 Redis 缓存
3. **CDN**: 静态资源使用 CDN
4. **负载均衡**: 使用 Nginx 或 HAProxy

## 安全建议

1. **HTTPS**: 使用 Let's Encrypt 配置 SSL
2. **API 认证**: 添加 API Key 或 JWT 认证
3. **防火墙**: 限制数据库端口访问
4. **备份**: 定期备份 PostgreSQL 数据库

