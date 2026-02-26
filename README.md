# MindWord

**MindWord** 是一个面向企业与个人的智能体（Agent）平台，基于大语言模型构建，集知识管理、自动化执行与对话能力于一体。

平台支持知识库构建、文档解析、向量检索、多模型接入与可视化工作流编排。通过将 OpenClaw 的 Skill 技能体系 集成为工作流节点（自动技能），MindWord 可以调用各类电脑操作能力，实现文件处理、系统操作、数据整理等自动化任务执行，让智能体真正“可执行”。

同时，MindWord 支持接入飞书，可一键部署为飞书 AI 助理，打通知识查询、任务处理与日常协作场景，成为你的私人智能助理。

产品采用简约式界面设计，操作清晰直观。通过灵活的工作流编排机制，可组合不同模型、工具与 MCP 组件，支持自定义工具扩展，并内置配置完成的工作流模板，帮助用户快速搭建、快速部署，实现从知识管理到自动执行的完整闭环。

## 界面功能

### 仪表盘

![alt text](image.png)

### 主界面
![alt text](image-1.png)

### 飞书AI助手编排
![alt text](image-2.png)

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- Docker & Docker Compose

### 方式一：本地开发（推荐开发调试时使用）

本地运行应用代码，仅用 Docker 启动基础设施（数据库、缓存等）。

#### 1. 启动基础设施

```bash
# 只启动 PostgreSQL、Milvus、Redis、One-API（不含 MindWord 应用）
docker-compose up -d postgres milvus redis one-api
```

#### 2. 启动后端

```bash
# 安装依赖
pip install -r requirements.txt

# 启动 API 服务
python main.py

# 启动文档处理 Worker（新终端）
python start_worker.py --mode pool --workers 2
```

> 本地启动时默认连接 `localhost:5433`（PostgreSQL）、`localhost:6379`（Redis）、`localhost:3005`（One-API），无需额外配置。

#### 3. 启动前端（可选，开发模式）

```bash
npm install
npm run dev
```

#### 4. 访问

- 管理后台：http://localhost:5173/admin（前端开发模式）
- 聊天页面：http://localhost:5173/chat（前端开发模式）
- API 文档：http://localhost:8000/docs

---

### 方式二：Docker 一键部署（推荐生产环境使用）

所有服务（含 MindWord 应用）全部通过 Docker 运行。

#### 1. 构建并启动全部服务

```bash
docker-compose up -d --build
```

#### 2. 仅重建应用（基础设施已在运行时）

```bash
docker-compose up -d --build mindword
```

#### 3. 单独构建镜像

```bash
# 构建镜像
docker build -t mindword .

<<<<<<< HEAD
# 运行（需先启动基础设施：docker-compose up -d postgres milvus redis one-api）
docker run -d --name mindword \
  --network apps_default \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql://postgres:postgrespwd@postgres:5432/db-default \
  -e REDIS_URL=redis://redis:6379/0 \
  -e ONE_API_BASE_URL=http://one-api:3000 \
  -e RUNNING_IN_DOCKER=1 \
  -e USE_MOCK_DATABASE=false \
  -e DEBUG=false \
  mindword
```

> **注意**：单独 `docker run` 时需加 `--network apps_default` 加入 compose 创建的网络，否则无法通过服务名访问 postgres、redis、one-api。
=======
```bash
docker-compose up -d
```
这将启动 PostgreSQL、Milvus、Redis 和 One-API 服务。


# 运行（确保基础设施已启动）

```bash
  docker run -d --name mindword -p 8000:8000 -e DATABASE_URL=postgresql://postgres:postgrespwd@host.docker.internal:5433/db-default -e
  REDIS_URL=redis://host.docker.internal:6379/0 -e MILVUS_HOST=host.docker.internal -e DEBUG=false mindword
```

或者（本地部署ollama服务，启动方式）
```bash
docker run -d `
--name mindword `
-p 8000:8000 `
-e DATABASE_URL=postgresql://postgres:postgrespwd@host.docker.internal:5433/db-default `
-e REDIS_URL=redis://host.docker.internal:6379/0 `
-e MILVUS_HOST=host.docker.internal `
-e OLLAMA_BASE_URL=http://host.docker.internal:11434 `
-e DEBUG=false `
mindword
```

>>>>>>> ef2698b4d41d704dcf3828acc1365558ef2c5a34

#### 4. 访问

- 管理后台：http://localhost:8000/admin
- 聊天页面：http://localhost:8000/chat
- API 文档：http://localhost:8000/docs
- 默认账号：`admin` / `admin`




## 版本说明

### 个人版（Personal Edition）— 开源

当前仓库为 **个人版**，采用开源协议发布，适合个人开发者和小团队使用。

**核心功能：**

- 知识库管理（文档上传、分段、向量检索）
- 多模型接入（通过 OneAPI 网关统一管理 OpenAI / Anthropic / 通义千问 / Kimi 等）
- Ollama 本地模型支持
- 应用创建与调试对话
- 工作流编排（可视化节点画布）
- 聊天端独立入口（可嵌入或独立部署）
- 飞书机器人集成
- 工具管理与调试

### 企业版（Enterprise Edition）

企业版在个人版基础上扩展，面向团队和组织级部署：

- **多租户**：支持多租户隔离，各租户数据与配置独立
- **权限管理**：基于 RBAC 的角色与权限体系，细粒度资源授权
- **多工作区**：支持创建多个工作区，按团队/项目划分资源与成员
- **系统管理**：用户管理、操作日志、资源授权、邮箱设置等

如需企业版部署或合作，请联系作者。

## 联系方式

- **作者邮箱**：xuwhiskey@163.com

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Vite + Element Plus + Pinia |
| 后端 | Python 3.10 + FastAPI + SQLAlchemy 2.0 (async) |
| 数据库 | PostgreSQL 15 |
| 向量数据库 | Milvus 2.3 |
| 缓存/队列 | Redis 7 |
| 模型网关 | One-API |

---

## 项目结构

```
项目根目录/
├── main.py                 # FastAPI 应用入口
├── start_worker.py         # 知识库文档处理 Worker
├── docker-compose.yml      # 基础设施编排
├── Dockerfile              # 多阶段构建（前端 + 后端）
├── requirements.txt        # Python 依赖
├── package.json            # 前端依赖
├── apps/                   # 后端模块
│   ├── application/        # 应用管理
│   ├── chat/               # 聊天与会话
│   ├── common/             # 公共组件（数据库、认证、中间件）
│   ├── dashboard/          # 仪表盘
│   ├── feishu/             # 飞书集成
│   ├── folders/            # 文件夹管理
│   ├── knowledge/          # 知识库、文档、段落
│   ├── license/            # 授权管理
│   ├── milvus/             # 向量检索服务
│   ├── models_provider/    # 模型提供商（OneAPI / Ollama）
│   ├── oss/                # 文件存储
│   ├── skills/             # 技能管理
│   ├── system_manage/      # 系统管理
│   ├── tools/              # 工具管理
│   ├── users/              # 用户与登录
│   ├── workflow_template/  # 工作流模板
│   └── workspace/          # 工作空间
├── config/                 # 后端配置
├── src/                    # 前端源码
│   ├── api/                # 接口封装
│   ├── components/         # 公共组件
│   ├── views/              # 页面视图
│   ├── router/             # 路由
│   ├── stores/             # Pinia 状态管理
│   ├── utils/              # 工具函数
│   ├── workflow/           # 工作流编排
│   ├── main.ts             # 管理端入口
│   └── chat.ts             # 聊天端入口
└── dist/                   # 前端构建产物
```



## 后端模块说明

| 模块 | 功能 |
|------|------|
| `application` | 应用 CRUD、工作流保存、调试对话、导入导出 |
| `chat` | 会话管理、流式对话、消息记录、TTS/STT |
| `knowledge` | 知识库、文档上传/解析、段落管理、向量检索 |
| `models_provider` | 模型注册与调用（OneAPI / Ollama） |
| `tools` | 自定义工具管理与调试 |
| `workspace` | 工作空间管理与成员角色 |
| `system_manage` | 用户管理、RBAC、资源授权、操作日志 |
| `milvus` | Milvus 向量检索与知识检索管道 |
| `feishu` | 飞书机器人 WebSocket 长连接集成 |
| `oss` | 文件上传/下载/管理 |

---

## License

本项目为个人版开源项目。企业版（功能）请联系作者获取授权。
