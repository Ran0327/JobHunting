## 变更说明

<!-- 这个 PR 做了什么，为什么需要 -->

## 关联 Issue

<!-- 如 Closes #123 -->

## 分层落位

<!-- 涉及哪些层，列出关键文件 -->

- API:
- Service:
- Repository:
- Entity / DTO / ORM:
- 前端:

## 测试

<!-- 说明如何验证；勾选已完成的项 -->

- [ ] 前端 `npm run typecheck`
- [ ] 前端 `npm run build`
- [ ] 后端 `ruff check .`
- [ ] 后端 `pytest -q`
- [ ] 手动验证（说明步骤）

## 数据库 / 部署

<!-- 是否新增迁移、环境变量、部署步骤 -->

- [ ] 无需数据库迁移
- [ ] 需要执行 `alembic upgrade head`（迁移文件：）
- [ ] 需要新增 / 修改环境变量：

## 检查清单

- [ ] API 层没有直接操作 ORM / Session
- [ ] Service 层没有直接依赖 SQLAlchemy Session
- [ ] Repository 层没有调用 `session.commit()`
- [ ] 提交中没有包含密钥、`.env` 或无关大文件
