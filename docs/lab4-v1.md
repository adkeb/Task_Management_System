# Lab4 第一版提交说明

## 完成范围

本版本是 Lab4 第一阶段可讲评半成品，基于 Lab1-Lab3 代码继续增量演化，没有重建系统。

已完成的操作日志类型：

1. 创建任务：个人任务和团队任务创建成功后写入 `CREATE` 日志。
2. 修改任务状态：任务状态发生变化后写入 `UPDATE_STATUS` 日志。

已完成的日志查看能力：

- 个人任务日志接口：`GET /api/tasks/<task_id>/logs`
- 团队任务日志接口：`GET /api/teams/<team_code>/tasks/<task_id>/logs`
- 任务详情弹窗展示最近操作日志，按时间倒序展示。
- 无日志时显示“暂无操作记录”。
- 无权限查看日志时由后端返回 403，前端显示错误提示。

## 数据库迁移说明

如果使用旧的 `backend/instance/tasks.db`，需要先执行已有迁移，补齐 Lab3 和 Lab4 所需表结构。

```bash
cd backend
python3 - <<'PY'
from app import create_app
from migrations.versions import _001_add_team_member_lifecycle as m001
from migrations.versions import _002_add_task_pending_reassign as m002
from migrations.versions import _003_add_team_deputy_owner as m003
from migrations.versions import _004_add_teams_active_and_member_lifecycle as m004
from migrations.versions import _005_add_activity_log_and_dependency_tables as m005

app = create_app()
with app.app_context():
    for migration in [m001, m002, m003, m004, m005]:
        migration.upgrade(app)
PY
```

如果允许清空本地数据，也可以重新初始化数据库：

```bash
cd backend
python3 db/init_db.py
```

注意：`db/init_db.py` 会删除并重建所有表，只适合演示库或测试库。

## 测试结果

后端回归测试：

```bash
cd backend
python3 -m pytest tests/ -q -s
```

当前结果：

```text
84 passed, 1 warning
```

前端构建：

```bash
cd frontend/merged
npm run build
```

当前结果：构建通过，仅存在 chunk 体积提示，不影响运行。

## 第一阶段测试用例设计

| 编号 | 覆盖范围 | 测试目标 | 前置条件 | 操作步骤 | 预期结果 |
|------|----------|----------|----------|----------|----------|
| TC-L1-01 | Lab1 回归 | 用户注册与登录可用 | 数据库已初始化或迁移完成 | 注册新用户；使用该用户名和密码登录 | 注册返回 201，登录返回 200，登录后可进入任务页面 |
| TC-L1-02 | Lab1 回归 | 个人任务基础 CRUD 可用 | 用户已登录 | 创建个人任务；查看列表；修改标题或状态；删除任务 | 任务能正确创建、展示、更新和删除，其他用户不可访问 |
| TC-L2-01 | Lab2 回归 | 团队角色权限控制可用 | 已有 Owner、Admin、Member 三类用户 | Owner 创建团队并添加成员；Member 尝试修改非状态字段 | Owner/Admin 可管理任务，Member 修改非状态字段返回 403 |
| TC-L3-01 | Lab3 回归 | 任务依赖限制可用 | 已有两个同范围任务 A、B | 设置 A 依赖 B；B 未完成时将 A 改为 DONE | 后端拒绝完成 A，并返回合理错误提示 |
| TC-L4-01 | Lab4 日志 | 创建任务生成操作日志 | 用户已登录 | 创建个人任务；打开任务详情或请求日志接口 | 返回一条 `CREATE` 日志，包含操作人、时间、任务范围和内容 |
| TC-L4-02 | Lab4 日志/权限 | 状态变更生成日志且越权不可查 | 用户 A 有任务，用户 B 已登录 | 用户 A 修改任务状态；用户 B 请求该任务日志 | 用户 A 可看到 `UPDATE_STATUS` 日志，用户 B 请求返回 403 |

## 第一阶段待补内容

- 最终版需要扩展到 4 类操作日志。
- 最终版测试用例需要扩展到 12 条，并补至少 4 张接口或前端截图。
- 最终版实验报告还需补充用户故事、设计决策、增量影响分析、AI 协作记录和 CodeArts 截图。
