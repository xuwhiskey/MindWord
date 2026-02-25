#!/bin/bash
set -e

# MindWord 入口脚本
# 同时启动 API 服务和文档处理 Worker

echo "Starting MindWord..."

# 启动文档处理 Worker（后台运行）
python start_worker.py --mode pool --workers "${WORKER_COUNT:-2}" &
WORKER_PID=$!
echo "Worker started (PID: $WORKER_PID)"

# 启动 API 服务（前台运行）
echo "Starting API server on ${API_HOST:-0.0.0.0}:${API_PORT:-8000}..."
python main.py &
API_PID=$!

# 等待任意进程退出
wait -n $WORKER_PID $API_PID

# 如果任一进程退出，终止另一个
echo "Process exited, shutting down..."
kill $WORKER_PID $API_PID 2>/dev/null || true
wait
