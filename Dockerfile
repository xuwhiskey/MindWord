# ============================================================
# MindWord Dockerfile — 多阶段构建
# Stage 1: 前端构建 (Node.js)
# Stage 2: 生产镜像 (Python)
# ============================================================

# ---- Stage 1: 前端构建 ----
    FROM docker.m.daocloud.io/library/node:22-slim AS frontend-builder

    WORKDIR /build
    
    # 先复制依赖文件，利用 Docker 缓存
    COPY package.json package-lock.json ./
    RUN npm ci --no-audit --no-fund
    
    # 复制前端源码并构建
    COPY src/ ./src/
    COPY admin.html chat.html ./
    COPY vite.config.ts tsconfig.json tsconfig.app.json tsconfig.node.json env.d.ts ./
    COPY env/ ./env/
    RUN npm run build-only && npm run build-only-chat
    
    
    # ---- Stage 2: 生产镜像 ----
    FROM docker.m.daocloud.io/library/python:3.10-slim
    
    # 系统依赖（psycopg2、python-magic、验证码字体等）
    RUN apt-get update && apt-get install -y --no-install-recommends \
        libpq-dev \
        libmagic1 \
        curl \
        fonts-dejavu-core \
        && rm -rf /var/lib/apt/lists/*

    # 系统依赖（psycopg2、python-magic、验证码字体等）  ARM64位开发板使用
    # RUN apt-get update && apt-get install -y --no-install-recommends \
    # gcc \
    # build-essential \
    # python3-dev \
    # libpq-dev \
    # libmagic1 \
    # curl \
    # fonts-dejavu-core \
    # && rm -rf /var/lib/apt/lists/*
    
    WORKDIR /app
    
    # 先复制依赖文件，利用 Docker 缓存
    COPY requirements.txt ./
    # 使用清华 PyPI 镜像加速 pip 安装
    RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple --no-cache-dir -r requirements.txt
    
    # 复制后端代码
    COPY main.py start_worker.py entrypoint.sh ./
    RUN sed -i 's/\r$//' entrypoint.sh
    COPY __init__.py ./
    COPY apps/ ./apps/
    COPY config/ ./config/
    COPY milvus.yaml ./
    
    # 复制前端构建产物
    COPY --from=frontend-builder /build/dist/ ./ui/dist/
    
    # 创建必要目录并设置权限
    RUN mkdir -p logs apps/oss/uploads && chmod +x entrypoint.sh
    
    # 环境变量默认值
    ENV PYTHONUNBUFFERED=1 \
        PYTHONIOENCODING=utf-8 \
        PYTHONUTF8=1 \
        TZ=Asia/Shanghai \
        API_HOST=0.0.0.0 \
        API_PORT=8000 \
        WORKER_COUNT=2
    
    EXPOSE 8000
    
    # 健康检查
    HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=30s \
        CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
    
    # 入口脚本同时启动 API 服务和文档处理 Worker
    ENTRYPOINT ["./entrypoint.sh"]