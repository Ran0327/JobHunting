# 职途 · 求职助手

一个面向求职者的辅助网站：职位浏览与收藏、简历管理、投递看板、模拟面试、社区分享、AI 助手和每日待办。

## 技术栈

- 前端：React 18 + TypeScript + Vite
- 后端：Python 3.12 + FastAPI + SQLAlchemy（异步）
- 数据库：PostgreSQL 16
- 缓存 / 会话：Redis 7
- 部署：Docker Compose
- AI：可切换 `mock` 或 OpenAI 兼容接口（默认 `mock`）

## 架构

后端严格采用 API / Service / Repository 三层架构（详见 `AGENTS.md`）：

| 层 | 职责 | 禁止 |
|---|---|---|
| API | 路由、DTO 校验、HTTP 状态码 | 操作 ORM / Session、提交事务 |
| Service | 业务规则、编排、UoW 事务边界 | 直接依赖 SQLAlchemy Session |
| Repository | 查询实现、ORM 与 Entity 转换 | 调用 `session.commit()` |
| UoW | 事务提交 / 回滚、Repository 生命周期 | 承载业务规则 |

三类模型严格分离：ORM Model（持久化）、Dataclass Entity（业务）、Pydantic DTO（接口）。

## 目录结构

```
.
├── src/                 # 前端源码（pages / components / api）
├── backend/
│   ├── app/
│   │   ├── api/         # API 层
│   │   ├── services/    # Service 层
│   │   ├── repositories/# Repository 层
│   │   ├── domain/      # Entity 与枚举
│   │   ├── schemas/     # Pydantic DTO
│   │   ├── db/          # 会话、UoW、ORM Model
│   │   └── integrations/# LLM、Redis、存储、浏览器采集
│   ├── alembic/         # 数据库迁移
│   └── tests/           # 单元测试
├── deploy/              # 浏览器采集容器
├── tools/               # 浏览器扩展 / 油猴脚本
├── docs/                # 设计与接口文档
├── docker-compose.yml
└── AGENTS.md            # 开发规范
```

## 本地开发

前置：Node 20、Python 3.12、Docker。

### 1. 启动数据库与 Redis

```bash
docker compose up -d db redis
```

### 2. 启动后端

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

后端默认运行在 `http://localhost:8000`，接口文档 `http://localhost:8000/docs`。

### 3. 启动前端

```bash
npm install
npm run dev
```

前端运行在 `http://localhost:5173`。Vite 已把 `/api` 代理到 `http://localhost:8000`。

### 或者：整套 Docker

```bash
docker compose up -d --build
```

API 暴露在 `http://localhost:18000`。

## 环境变量

```bash
cp .env.example .env
```

关键项：

- `POSTGRES_PASSWORD`：数据库密码
- `INGEST_TOKEN`：采集脚本推送职位时使用的令牌，生产环境务必改成随机值
- `LLM_PROVIDER` / `LLM_API_KEY` / `LLM_MODEL`：AI 服务配置
- `SESSION_COOKIE_SECURE` / `SESSION_COOKIE_SAMESITE`：Cookie 安全策略

`.env` 已被 `.gitignore` 忽略，不要提交真实密钥。

## 测试与检查

```bash
# 前端
npm run typecheck
npm run build

# 后端
cd backend
ruff check .
pytest -q
```

## 协作流程

- `main` 为稳定分支，禁止直接提交；所有改动走功能分支 + Pull Request。
- 分支命名：`feat/xxx`、`fix/xxx`、`docs/xxx`、`chore/xxx`。
- 提交信息：`类型: 中文说明`，如 `feat: 新增每日待办`。
- 一个提交只做一件事；一个 PR 只解决一个主题。
- 合并前需通过 CI（typecheck、build、ruff、pytest）。

提交示例：

```bash
git switch -c feat/your-feature
# ...修改代码...
git add -A
git commit -m "feat: 你的功能说明"
git push -u origin feat/your-feature
```

## 职位采集

`tools/` 下提供浏览器扩展和油猴脚本，在已登录的招聘网站上采集岗位，通过 `INGEST_TOKEN` 推送到后端。详见 `tools/zhitu-collector-extension/README.md`。
