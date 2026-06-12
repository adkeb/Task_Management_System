# 任务管理系统

一个前后端分离的任务管理系统，支持个人任务、团队协作、角色权限、任务依赖、标签、成员生命周期处理和任务操作日志。

本仓库已按开源发布场景整理文档，避免包含个人姓名、班级信息、内部协作安排、课程提交要求和其他不适合公开的信息。

## 功能特性

- 用户注册、登录、退出和个人资料管理
- 个人任务创建、查看、更新、删除
- 任务状态、优先级、截止时间和标签管理
- 团队创建、成员管理、角色管理和所有权转让
- 团队任务分配和 Owner/Admin/Member 权限边界
- 任务依赖管理、循环依赖检查和完成状态约束
- 成员离队、成员移除、Owner 离队、团队解散等生命周期处理
- 任务操作日志，覆盖创建、状态变更、信息变更和依赖变更
- 前端任务详情页展示操作日志时间线
- 后端回归测试覆盖任务、团队、依赖、生命周期、迁移和日志行为

## 技术栈

### 后端

- Flask
- SQLAlchemy
- Flask-JWT-Extended
- flask-cors
- SQLite 默认数据库
- pytest

### 前端

- React
- Vite
- React Router
- Axios
- TailwindCSS
- Framer Motion
- Lucide React

## 项目结构

```text
Task_Management_System/
├── backend/
│   ├── api/                 # Flask 路由层
│   ├── db/                  # SQLAlchemy 模型和数据库初始化
│   ├── migrations/          # SQLite 兼容迁移脚本
│   ├── services/            # 业务服务层
│   ├── tests/               # 后端回归测试
│   ├── utils/               # 常量、校验器和异常定义
│   ├── app.py               # Flask 应用工厂和开发入口
│   └── requirements.txt
├── frontend/merged/
│   ├── src/
│   │   ├── api/             # Axios API 模块
│   │   ├── components/      # 通用 React 组件
│   │   ├── hooks/           # 页面和领域 Hook
│   │   ├── pages/           # 路由页面
│   │   ├── constants/
│   │   └── utils/
│   ├── package.json
│   └── vite.config.js
└── docs/                    # 可选的公开文档目录
```

## 快速启动

### 后端

```bash
cd backend
pip install -r requirements.txt
python db/init_db.py
python app.py
```

后端默认运行在 `http://127.0.0.1:5000`。

### 前端

```bash
cd frontend/merged
npm install
npm run dev
```

前端默认运行在 `http://localhost:5173`，并通过 Vite 代理将 `/api` 请求转发到后端。

## 验证命令

后端测试：

```bash
cd backend
python -m pytest tests/ -q -s
```

前端检查和构建：

```bash
cd frontend/merged
npm run lint
npm run build
```

## API 概览

### 认证

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/api/auth/register` | 注册用户 |
| `POST` | `/api/auth/login` | 登录并写入认证 Cookie |
| `POST` | `/api/auth/logout` | 退出登录 |
| `GET` | `/api/auth/me` | 获取当前用户 |

### 个人任务

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/tasks` | 获取个人任务和分配给自己的团队任务 |
| `POST` | `/api/tasks` | 创建个人任务 |
| `GET` | `/api/tasks/<task_id>` | 获取个人任务详情 |
| `PUT` | `/api/tasks/<task_id>` | 更新个人任务 |
| `DELETE` | `/api/tasks/<task_id>` | 删除个人任务 |
| `GET` | `/api/tasks/<task_id>/dependencies` | 获取任务依赖 |
| `POST` | `/api/tasks/<task_id>/dependencies/<depends_on_id>` | 添加依赖 |
| `DELETE` | `/api/tasks/<task_id>/dependencies/<depends_on_id>` | 移除依赖 |
| `GET` | `/api/tasks/<task_id>/logs` | 获取任务操作日志 |

### 团队

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/teams` | 获取当前用户所在团队 |
| `POST` | `/api/teams` | 创建团队 |
| `GET` | `/api/teams/<team_code>` | 获取团队详情 |
| `POST` | `/api/teams/<team_code>/members` | 添加团队成员 |
| `PUT` | `/api/teams/<team_code>/members/<user_id>/role` | 更新成员角色 |
| `DELETE` | `/api/teams/<team_code>/members/<user_id>` | 移除成员 |
| `PUT` | `/api/teams/<team_code>/transfer` | 转让所有权 |
| `POST` | `/api/teams/<team_code>/leave` | 离开团队 |
| `POST` | `/api/teams/<team_code>/leave-with-transfer` | Owner 转让后离队 |
| `DELETE` | `/api/teams/<team_code>/dissolve` | 解散团队 |

### 团队任务

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/teams/<team_code>/tasks` | 获取团队任务 |
| `POST` | `/api/teams/<team_code>/tasks` | 创建团队任务 |
| `PUT` | `/api/teams/<team_code>/tasks/<task_id>` | 更新团队任务 |
| `DELETE` | `/api/teams/<team_code>/tasks/<task_id>` | 删除团队任务 |
| `GET` | `/api/teams/tasks/assigned` | 获取分配给自己的团队任务 |
| `GET` | `/api/teams/<team_code>/tasks/<task_id>/dependencies` | 获取团队任务依赖 |
| `POST` | `/api/teams/<team_code>/tasks/<task_id>/dependencies/<depends_on_id>` | 添加团队任务依赖 |
| `DELETE` | `/api/teams/<team_code>/tasks/<task_id>/dependencies/<depends_on_id>` | 移除团队任务依赖 |
| `GET` | `/api/teams/<team_code>/tasks/<task_id>/logs` | 获取团队任务操作日志 |

## 权限模型

| 角色 | 创建团队任务 | 更新任务 | 删除任务 | 管理成员 | 管理依赖 |
|---|---:|---:|---:|---:|---:|
| Owner | 是 | 是 | 是 | 是 | 是 |
| Admin | 是 | 是 | 是 | 否 | 是 |
| Member | 否 | 仅可更新分配给自己的任务状态 | 否 | 否 | 否 |

## 操作日志

任务操作日志覆盖以下类型：

- `CREATE`
- `UPDATE_STATUS`
- `UPDATE_INFO`
- `DEPENDENCY_CHANGE`

日志按个人任务或团队任务隔离。无权限用户请求日志接口时会收到 `403`，不会返回日志详情。

## 许可证

当前仓库尚未包含许可证文件。如需公开复用、修改或分发，请在发布前补充合适的开源许可证。
