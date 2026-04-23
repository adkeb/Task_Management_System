# Task Management System 前端接口说明

## 1. 通用约定

### 1.1 基础信息
- Base URL: `/api`
- Content-Type: `application/json`
- 鉴权方式: `Authorization: Bearer <token>`
- 前端统一请求封装: `src/api/request.js`

### 1.2 统一错误格式（前端处理后）
前端拦截器会将错误转换为以下结构：

```json
{
  "message": "错误消息",
  "status": 401,
  "data": {}
}
```

说明：
- 401 时前端会自动清理本地 `token` 与 `user`。

---

## 2. 认证模块 Auth

### 2.1 登录
- Method: `POST`
- Path: `/auth/login`
- Body:

```json
{
  "username": "alice",
  "password": "******"
}
```

- Success Response (示例):

```json
{
  "token": "jwt_token",
  "user": {
    "id": 1,
    "username": "alice"
  }
}
```

### 2.2 注册
- Method: `POST`
- Path: `/auth/register`
- Body:

```json
{
  "username": "alice",
  "password": "******"
}
```

### 2.3 获取当前登录态
- Method: `GET`
- Path: `/auth/me`
- Auth: 需要

---

## 3. 用户模块 Users

### 3.1 获取个人资料
- Method: `GET`
- Path: `/users/profile`
- Auth: 需要
- Response (示例):

```json
{
  "id": 1,
  "username": "alice",
  "nickname": "Alice",
  "avatar_url": "...",
  "bio": "..."
}
```

### 3.2 更新个人资料
- Method: `PUT`
- Path: `/users/profile`
- Auth: 需要
- Body: 支持 `nickname`、`bio`、`avatar_url`

---

## 4. 标签模块 Tags

### 4.1 获取标签列表
- Method: `GET`
- Path: `/tags`
- Auth: 需要

### 4.2 创建标签
- Method: `POST`
- Path: `/tags`
- Auth: 需要

### 4.3 更新标签
- Method: `PUT`
- Path: `/tags/:tag_id`
- Auth: 需要

### 4.4 删除标签
- Method: `DELETE`
- Path: `/tags/:tag_id`
- Auth: 需要

---

## 5. 个人任务模块 Tasks

### 5.1 创建任务
- Method: `POST`
- Path: `/tasks`
- Auth: 需要
- Body (示例):

```json
{
  "title": "完成周报",
  "description": "整理本周进展",
  "status": "pending",
  "priority": "medium",
  "deadline": "2026-04-22T18:00:00",
  "tag_id": 3
}
```

### 5.2 获取任务列表
- Method: `GET`
- Path: `/tasks`
- Auth: 需要
- Query:
  - `page`
  - `size`
  - `tag_id`
  - `sort_by`: `created_at | priority | status | deadline`
  - `order`: `asc | desc`
- Response（分页）:

```json
{
  "items": [],
  "pages": 3,
  "page": 1,
  "size": 10,
  "total": 26
}
```

说明：
- `items` 为当前页数据数组
- `pages` 为总页数，前端分页控件依赖它
- `total`、`page`、`size` 可选，但建议返回，便于前端和调试

### 5.3 获取单个任务
- Method: `GET`
- Path: `/tasks/:id`
- Auth: 需要

### 5.4 更新任务
- Method: `PUT`
- Path: `/tasks/:id`
- Auth: 需要

### 5.5 删除任务
- Method: `DELETE`
- Path: `/tasks/:id`
- Auth: 需要

### 5.6 获取任务统计
- Method: `GET`
- Path: `/tasks/stats`
- Auth: 需要

---

## 6. 团队模块 Teams

### 6.1 获取我所在团队
- Method: `GET`
- Path: `/teams`
- Auth: 需要

### 6.2 创建团队
- Method: `POST`
- Path: `/teams`
- Auth: 需要
- Body (示例):

```json
{
  "name": "前端研发组"
}
```

### 6.3 获取团队详情
- Method: `GET`
- Path: `/teams/:team_id`
- Auth: 需要

### 6.4 添加团队成员（Owner）
- Method: `POST`
- Path: `/teams/:team_id/members`
- Auth: 需要
- Body (示例):

```json
{
  "username": "bob"
}
```

### 6.5 修改成员角色（Owner）
- Method: `PUT`
- Path: `/teams/:team_id/members/:user_id/role`
- Auth: 需要
- Body:

```json
{
  "role": "Admin"
}
```

---

## 7. 团队任务模块 Team Tasks

> 以下接口为当前前端已对接能力（部分需后端按此契约实现）。

### 7.1 获取团队任务列表
- Method: `GET`
- Path: `/teams/:team_id/tasks`
- Auth: 需要
- Query:
  - `page`
  - `size`
  - `tag_id`
  - `sort_by`: `created_at | priority | status | deadline`
  - `order`: `asc | desc`
- 典型用途: 团队空间任务看板
- Response（分页）:

```json
{
  "items": [],
  "pages": 2,
  "page": 1,
  "size": 9,
  "total": 14
}
```

说明：
- 团队页前端与个人任务页同构，会直接使用 `items` 渲染列表、使用 `pages` 驱动分页
- 若后端暂时无法分页，也可以返回完整数组，但长期建议保持上述分页结构一致

### 7.1.1 获取团队任务标签
- Method: `GET`
- Path: `/teams/:team_id/tags`
- Auth: 需要
- 典型用途: 团队任务筛选标签（避免误用个人标签）

### 7.2 获取分配给我的团队任务
- Method: `GET`
- Path: `/teams/tasks/assigned`
- Auth: 需要
- Query:
  - `assigned_to=me`（前端默认携带）
  - `sort_by`
  - `order`
- 典型用途: 个人任务页融合展示
- Response（建议分页返回）:

```json
{
  "items": [
    {
      "id": 101,
      "title": "修复登录态过期处理",
      "description": "...",
      "status": "in_progress",
      "priority": "high",
      "deadline": "2026-04-25T18:00:00",
      "tag_id": 2,
      "team_id": 7,
      "team_name": "平台组",
      "assignee_id": 1,
      "assignee_name": "alice",
      "created_at": "2026-04-20T09:00:00",
      "updated_at": "2026-04-22T10:00:00"
    }
  ],
  "pages": 1,
  "page": 1,
  "size": 20,
  "total": 1
}
```

说明：
- 该接口用于“个人页 + 团队分配任务”混合展示，当前前端会优先读取 `items`，分页能力则依赖 `pages`
- 如果后端提供的是非分页数组，前端仍可兼容，但将失去标准分页体验

### 7.3 创建团队任务（Owner/Admin）
- Method: `POST`
- Path: `/teams/:team_id/tasks`
- Auth: 需要
- Body: 同个人任务，可扩展 `assignee_id`

### 7.4 更新团队任务（Owner/Admin）
- Method: `PUT`
- Path: `/teams/:team_id/tasks/:task_id`
- Auth: 需要
- Query (可选):
  - `member_scope=self_assigned`
- Body:
  - Owner/Admin: 可提交完整任务字段（标题、描述、状态、优先级、截止时间、指派人等）
  - Member: 仅允许提交 `status`，且仅能更新分配给自己的任务

说明：
- 当 Member 提交更新时，前端会附带 `member_scope=self_assigned`，后端需据此执行任务级权限校验。

### 7.5 删除团队任务（Owner/Admin）
- Method: `DELETE`
- Path: `/teams/:team_id/tasks/:task_id`
- Auth: 需要

---

## 8. 前端权限策略（当前实现）

### 8.1 团队空间 TeamSpacePage
- Owner/Admin: 可创建、编辑、删除团队任务
- Member: 仅可更新“分配给自己”的任务状态
- Member 对非自己被指派的团队任务为只读查看

### 8.2 个人任务页 TasksPage
- 个人任务: 可按既有流程管理
- 团队分配任务: 在个人页仅展示与查看，不允许编辑/删除，提示前往团队空间操作

---

## 9. 联调建议

1. 优先保证 Team Tasks 5 个接口与字段一致，尤其是 `team_name`、`assignee_name`。
2. 建议后端统一返回 `items` 数组结构，减少前端兼容分支。
3. 建议对权限失败统一返回 403 + `message`，前端可直接透传提示。
