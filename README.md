# 任务管理系统 - Lab1 + Lab2 + Lab3

## 项目概述

一个前后端分离的任务管理系统，完成 Lab1、Lab2 和 Lab3 要求的功能。系统支持用户注册、登录和个人任务管理，实现了完整的认证授权机制和任务 CRUD 功能，并支持团队协作（基于 RBAC 角色权限管理）。

- **Lab1**：基础功能，用户注册登录与个人任务管理
- **Lab2**：增量引入团队创建、成员管理、角色权限控制、Owner 转让等功能
- **Lab3**：复杂业务规则下的需求分析与系统演化，引入任务依赖关系、成员生命周期管理、团队解散等高级功能

## 技术栈

### 后端
- **框架**: Flask + Blueprint 模式
- **ORM**: SQLAlchemy（SQLite 数据库）
- **认证**: Flask-JWT-Extended（JWT Token，1小时过期）
- **CORS**: flask-cors
- **安全**: Werkzeug 密码哈希、登录限流（自定义）

### 前端
- **框架**: React 19 + Vite
- **路由**: React Router DOM
- **HTTP 客户端**: Axios（含 Token 自动注入和 401 处理）
- **样式**: TailwindCSS
- **动画**: Framer Motion
- **图标**: Lucide React
- **时间处理**: dayjs

## 项目结构

```
Task_Management_System/
├── backend/                    # 后端服务
│   ├── api/                    # API 接口层
│   │   ├── auth.py            # 认证接口（注册/登录/me）
│   │   ├── tags.py            # 个人标签管理接口
│   │   ├── tasks.py           # 个人任务 CRUD 接口（含依赖管理）
│   │   ├── users.py           # 用户资料管理接口
│   │   ├── teams.py           # 团队管理接口（创建/成员/RBAC/解散/转让）
│   │   └── teams_tasks.py     # 团队任务 CRUD 接口（含依赖管理）
│   ├── db/                     # 数据库层
│   │   ├── database.py        # SQLAlchemy 实例
│   │   ├── models.py          # User/Team/TeamMember/Task/Tag 模型（含依赖关系表）
│   │   ├── init_db.py         # 数据库初始化
│   │   └── test_data.py       # 新用户默认标签数据
│   ├── services/               # 业务逻辑层
│   │   ├── task_service.py    # 任务核心逻辑（统一查询引擎、依赖处理、成员离队处理）
│   │   ├── dependency_service.py # 依赖图服务（环路检测、作用域校验、DTO序列化）
│   │   ├── tag_service.py     # 标签逻辑
│   │   └── utils.py           # 辅助函数（用户团队角色查询）
│   ├── tests/                  # 测试目录
│   │   └── lab3/              # Lab3 专项测试
│   │       ├── test_dependency_isolation.py      # 依赖隔离测试
│   │       ├── test_member_leave.py              # 成员离开测试
│   │       ├── test_owner_transfer_and_dissolve.py # Owner转让与团队解散测试
│   │       └── test_team_dependency_permissions.py # 团队依赖权限测试
│   ├── utils/                  # 工具层
│   │   ├── constants.py       # 常量定义
│   │   ├── exceptions.py      # 自定义异常
│   │   ├── validators.py      # 字段验证器
│   │   └── login_limiter.py   # 登录限流器
│   ├── app.py                  # Flask 应用入口
│   ├── config.py               # 配置文件
│   └── requirements.txt        # Python 依赖
│
├── frontend/merged/            # 前端应用
│   ├── src/
│   │   ├── api/               # API 调用模块
│   │   │   ├── request.js     # Axios 实例（含拦截器）
│   │   │   ├── auth.js        # 认证 API
│   │   │   ├── tasks.js       # 个人任务 API
│   │   │   ├── tags.js        # 标签 API
│   │   │   ├── teams.js       # 团队 API（含删除/退出/移除成员/转让 Owner）
│   │   │   ├── users.js       # 用户资料 API
│   │   │   └── const.js       # 常量定义
│   │   ├── pages/             # 页面组件
│   │   │   ├── Login.jsx      # 登录页面
│   │   │   ├── Register.jsx   # 注册页面
│   │   │   ├── TasksPage.jsx  # 个人任务列表页
│   │   │   ├── PanoramaPage.jsx # 任务全景视图页
│   │   │   ├── ProfilePage.jsx # 个人信息主页
│   │   │   ├── TeamsPage.jsx   # 团队列表页
│   │   │   └── TeamSpacePage.jsx # 团队工作空间
│   │   ├── components/        # 公共组件
│   │   │   ├── TaskCard.jsx   # 任务卡片（含依赖状态展示）
│   │   │   ├── TaskModal.jsx  # 任务创建/编辑弹窗
│   │   │   ├── TaskTags.jsx   # 标签管理组件
│   │   │   ├── DependencyManager.jsx # 依赖关系管理组件
│   │   │   ├── TaskDeleteConfirm.jsx # 任务删除确认组件
│   │   │   ├── OwnerTransferModal.jsx # Owner转让弹窗组件
│   │   │   ├── ProtectedRoute.jsx # 路由守卫
│   │   │   └── ...            # 更多组件
│   │   ├── constants/
│   │   │   └── index.js       # 全局常量配置
│   │   ├── utils/
│   │   │   └── time.js        # 时间处理与时区转换工具
│   │   ├── App.jsx            # 路由配置
│   │   └── main.jsx           # 入口文件
│   ├── index.html             # HTML 模板
│   ├── package.json           # 依赖配置
│   └── vite.config.js         # Vite 配置（含代理）
│
└── .gitignore                  # Git 忽略配置
```

---
## 一、启动指南

### 1.1 后端启动

```bash
# 进入后端目录
cd backend

# 安装依赖
pip3 install -r requirements.txt | pip install -r requirements.txt

# 初始化数据库
python3 db/init_db.py | python db/init_db.py

# 启动服务
python3 app.py | python app.py
```

后端地址: `http://localhost:5000`

### 1.2 前端启动

```bash
# 进入前端目录
cd frontend/merged

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端地址: `http://localhost:5173`

### 1.3 访问应用

1. 打开浏览器访问 `http://localhost:5173`
2. 注册新账号或使用测试账号登录
3. 进入任务管理页面进行任务操作

---

## 二、后端 API 设计

### 2.1 认证接口 (`/api/auth`)

| 方法 | 端点 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| POST | `/register` | 用户注册 | `{username, password}` | `{message}` |
| POST | `/login` | 用户登录 | `{username, password}` | `{access_token, user_id, username}` |
| GET | `/me` | 获取当前用户 | - (需认证) | `{id, username, nickname, ...}` |

### 2.2 个人任务接口 (`/api/tasks`)

| 方法 | 端点 | 说明 | 认证 | 请求体 |
|------|------|------|------|--------|
| GET | `/` | 获取个人任务列表（含分配的团队任务） | ✅ | - |
| POST | `/` | 创建个人任务 | ✅ | `{title, description, status, priority, deadline, tag_id}` |
| GET | `/<id>` | 获取任务详情 | ✅ | - |
| PUT | `/<id>` | 更新任务 | ✅ | `{title, description, status, priority, deadline, tag_id}` |
| DELETE | `/<id>` | 删除任务 | ✅ | - |
| GET | `/stats` | 任务统计（按状态/优先级/标签/过期） | ✅ | - |
| GET | `/<id>/dependencies` | 获取任务依赖关系 | ✅ | - |
| POST | `/<id>/dependencies/<depends_on_id>` | 添加前置依赖 | ✅ | - |
| DELETE | `/<id>/dependencies/<depends_on_id>` | 移除前置依赖 | ✅ | - |
| POST | `/dependencies/circular-check` | 检查循环依赖 | ✅ | `{task_id, depends_on_id}` |

### 2.3 标签接口 (`/api/tags`)

| 方法 | 端点 | 说明 | 认证 | 请求体 |
|------|------|------|------|--------|
| GET | `/` | 获取个人标签列表 | ✅ | - |
| POST | `/` | 创建个人标签 | ✅ | `{name, color}` |
| PUT | `/<id>` | 更新标签 | ✅ | `{name, color}` |
| DELETE | `/<id>` | 删除标签 | ✅ | - |

### 2.4 团队管理接口 (`/api/teams`)

> 注：`team_code` 为 7 位数字团队编号，创建时自动生成，不重复。

| 方法 | 端点 | 说明 | 认证 | 请求体 |
|------|------|------|------|--------|
| POST | `/` | 创建团队 | ✅ | `{name}` |
| GET | `/` | 获取当前用户所有团队 | ✅ | - |
| GET | `/<team_code>` | 获取团队详情和成员列表 | ✅ | - |
| POST | `/<team_code>/members` | 添加团队成员（仅 Owner） | ✅ | `{user_id}` |
| PUT | `/<team_code>/members/<user_id>/role` | 修改成员角色（仅 Owner） | ✅ | `{role}` |
| PUT | `/<team_code>/transfer` | 转让 Owner 权限（仅 Owner） | ✅ | `{user_id}` |
| DELETE | `/<team_code>/members/<user_id>` | 移除成员（仅 Owner） | ✅ | - |
| POST | `/<team_code>/leave` | 退出团队 | ✅ | - |
| POST | `/<team_code>/leave-with-transfer` | Owner 转让并离开 | ✅ | `{successor_id}` (可选) |
| DELETE | `/<team_code>/dissolve` | 解散团队（仅 Owner） | ✅ | - |
| GET | `/<team_code>/available-members` | 搜索可邀请用户（仅 Owner） | ✅ | - |
| PUT | `/<team_code>/deputy-owner` | 设置副 Owner（仅 Owner） | ✅ | `{deputy_owner_id}` |
| GET | `/<team_code>/deputy-owner` | 获取副 Owner | ✅ | - |
| DELETE | `/<team_code>/deputy-owner` | 移除副 Owner（仅 Owner） | ✅ | - |

### 2.5 团队任务接口 (`/api/teams/<team_code>/tasks`)

| 方法 | 端点 | 说明 | 认证 | 请求体 |
|------|------|------|------|--------|
| GET | `/<team_code>/tasks` | 获取团队任务列表 | ✅ | - |
| POST | `/<team_code>/tasks` | 创建团队任务（Owner/Admin） | ✅ | `{title, description, status, priority, deadline, tag_id, assignee_id}` |
| PUT | `/<team_code>/tasks/<task_id>` | 更新团队任务（Owner/Admin/Member 仅状态） | ✅ | `{...}` |
| DELETE | `/<team_code>/tasks/<task_id>` | 删除团队任务（Owner/Admin） | ✅ | - |
| GET | `/tasks/assigned` | 跨团队获取分配给自己的任务 | ✅ | - |
| GET | `/<team_code>/tags` | 获取团队标签列表 | ✅ | - |
| GET | `/<team_code>/tasks/<task_id>/dependencies` | 获取团队任务依赖关系 | ✅ | - |
| POST | `/<team_code>/tasks/<task_id>/dependencies/<depends_on_id>` | 添加团队任务依赖（Admin/Owner） | ✅ | - |
| DELETE | `/<team_code>/tasks/<task_id>/dependencies/<depends_on_id>` | 移除团队任务依赖（Admin/Owner） | ✅ | - |
| POST | `/<team_code>/tasks/dependencies/circular-check` | 检查团队任务循环依赖 | ✅ | `{task_id, depends_on_id}` |

### 2.6 健康检查接口

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| GET | `/api/current-user` | 获取当前登录用户信息 |

---

## 三、数据模型设计

### User 模型
```
{
    id: int,                    # 主键
    username: str,              # 唯一，20字符限制，必填
    email: str,                 # 邮箱，120字符限制（可选）
    password_hash: str,         # 哈希存储，128字符限制
    nickname: str,              # 昵称，20字符限制
    avatar_url: str,            # 头像路径（Text 类型），默认 '/default-avatar.jpg'
    bio: str,                   # 个人简介，200字符限制
    created_at: datetime,       # 创建时间，默认为 UTC
    tags: list[Tag],            # 关联的个人标签（级联删除）
    tasks: list[Task]           # 关联的任务列表（级联删除）
}
```

### Team 模型
```
{
    id: int,                    # 内部主键（自增）
    code: str,                  # 7 位团队编号，唯一标识，对外 API 使用
    name: str,                  # 团队名称，64字符限制
    description: str,           # 团队描述，255字符限制
    owner_id: int,              # 创建者，外键关联 users.id
    deputy_owner_id: int,       # 副 Owner（可选），外键关联 users.id
    is_active: bool,            # 团队是否活跃（解散后为 False）
    created_at: datetime,       # 创建时间
    members: list[TeamMember],  # 团队成员（级联删除）
    tasks: list[Task],          # 团队任务（级联删除）
    tags: list[Tag]             # 团队标签（级联删除）
}
```

### TeamMember 模型
```
{
    user_id: int,               # 复合主键，外键关联 users.id
    team_id: int,               # 复合主键，外键关联 teams.id
    role: str,                  # 角色：owner / admin / member
    is_active: bool,            # 是否活跃（离队后为 False）
    joined_at: datetime,        # 加入时间
    left_at: datetime,          # 离队时间（可选）
    user: User                  # 反向关联用户
}
```

### Task 模型
```
{
    id: int,                    # 主键
    title: str,                 # 标题，100字符限制，必填
    description: str,           # 详细描述，500字符限制
    status: str,                # 状态，默认 'pending'
    priority: str,              # 优先级，默认 'medium'
    deadline: datetime,         # 截止时间（可选）
    created_at: datetime,       # 创建时间，默认为 UTC
    updated_at: datetime,       # 最后更新时间（自动更新）
    user_id: int,               # 创建者，外键关联 users.id
    team_id: int,               # 团队归属，NULL 表示个人任务
    assignee_id: int,           # 执行者（团队任务），外键关联 users.id
    tag_id: int,                # 标签，外键关联 tags.id（删除标签时置空）
    pending_reassign: bool,     # 是否等待重新分配（成员离队后为 True）
    is_overdue: bool            # 动态字段：基于当前 UTC 时间判定是否过期
    dependencies: list[Task],   # 前置依赖任务列表
    dependent_tasks: list[Task] # 后继依赖任务列表
}
```

### task_dependencies 关联表
```
{
    task_id: int,               # 任务ID，外键关联 tasks.id（级联删除）
    depends_on_id: int,         # 前置任务ID，外键关联 tasks.id（级联删除）
    # 约束：task_id != depends_on_id（禁止自环）
    # 约束：(task_id, depends_on_id) 唯一
}
```

### Tag 模型
```
{
    id: int,                    # 主键
    name: str,                  # 标签名，20字符限制，必填
    color: str,                 # 十六进制颜色值，默认 DEFAULT_TAG_COLOR
    user_id: int,               # 个人标签归属，外键关联 users.id
    team_id: int,               # 团队标签归属，外键关联 teams.id
    # 约束：同一 user_id 或 team_id 下 name 必须唯一
}
```

### RBAC 角色权限

| 角色 | 创建任务 | 更新任务 | 删除任务 | 管理成员 | 转让 Owner | 添加成员 | 管理依赖 |
|------|----------|----------|----------|----------|------------|----------|----------|
| Owner | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Admin | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ |
| Member | ❌ | 仅状态 | ❌ | ❌ | ❌ | ❌ | ❌ |

> Owner 转让：Owner 可将所有权转让给团队成员，转让后自身降级为 Admin，被转让方成为新的 Owner。团队中始终只有一个 Owner。

---

## Lab3 功能说明

### 一、任务依赖关系

#### 1.1 功能概述

系统支持任务间依赖关系的建立，用于表达任务的先后顺序约束。

#### 1.2 依赖规则

| 规则 | 说明 |
|------|------|
| 作用域隔离 | 个人任务只能依赖同一用户的其他个人任务；团队任务只能依赖同一团队的其他任务 |
| 禁止自环 | 任务不能依赖自身 |
| 禁止循环 | 通过 DFS 算法检测，防止形成环路 |
| 深度防御 | 依赖链最大深度限制为 20，防止无限递归 |
| DONE 状态约束 | 存在未完成前置任务时，不能将任务标记为 DONE |

#### 1.3 设计决策

**选择多对多依赖模型**：
- 一个任务可以依赖多个前置任务
- 一个任务可以被多个后继任务依赖
- 使用关联表 `task_dependencies` 实现

**环路检测算法**：
- 采用 DFS（深度优先搜索）算法
- 从待添加的前置任务出发，沿后继链遍历
- 若遍历过程中遇到当前任务，则形成环路

### 二、删除任务时的依赖处理

#### 2.1 策略选择

**采用"有后继则阻断"策略**：

| 场景 | 处理方式 |
|------|----------|
| 任务被其他任务依赖（有后继） | ❌ 禁止删除，抛出 BusinessRuleError |
| 任务无后继依赖 | ✅ 清理前置关联后物理删除 |

#### 2.2 选择理由

1. **数据一致性**：避免删除任务后导致依赖链断裂
2. **用户体验**：明确提示用户需要先解除后继依赖
3. **审计追溯**：删除操作记录审计日志

### 三、团队成员离开与移除

#### 3.1 功能支持

| 操作 | 说明 |
|------|------|
| Owner 移除成员 | Owner 可将 Member 或 Admin 移出团队 |
| 成员主动离开 | Member 或 Admin 可主动离开团队 |
| 权限失效 | 离开后无法访问或操作该团队任务 |

#### 3.2 任务处理策略

**采用"未完成任务退回公海池"策略**：

| 任务状态 | 处理方式 |
|----------|----------|
| 已完成 (DONE) | 保留原 assignee_id 供审计 |
| 未完成 (PENDING/IN_PROGRESS) | assignee_id 置空，退回公海池 |
| pending_reassign 标记 | 设置为 True，标识需要重新分配 |

#### 3.3 选择理由

1. **任务连续性**：未完成任务不会因成员离开而丢失
2. **灵活性**：Owner 可以重新分配任务给其他成员
3. **审计保留**：已完成任务保留原负责人记录

### 四、Owner 离开与团队解散

#### 4.1 Owner 离开策略

**采用"转让所有权后离开"策略**：

| 场景 | 处理方式 |
|------|----------|
| Owner 想离开团队 | 必须先转让所有权 |
| 转让方式 | 手动指定继任者 或 自动选择（副 Owner > Admin > Member） |
| 转让后 | 原 Owner 降级为 Member 并离队 |

#### 4.2 团队解散策略

**采用"任务转为个人任务"策略**：

| 数据类型 | 处理方式 |
|----------|----------|
| 团队任务 | team_id 置空，转为个人任务 |
| 任务标签 | 添加"解散团队任务"特殊标签 |
| 成员关系 | 所有成员 is_active 设为 False |
| 团队状态 | is_active 设为 False |

#### 4.3 选择理由

1. **数据保留**：团队任务不会因解散而丢失
2. **可追溯**：通过特殊标签标识原团队任务
3. **Owner 保护**：防止 Owner 直接离开导致团队无主

### 五、前端功能扩展

#### 5.1 任务详情页

| 功能 | 说明 |
|------|------|
| 前置任务展示 | 显示当前任务依赖的所有前置任务 |
| 后继任务展示 | 显示依赖当前任务的所有后继任务 |
| DONE 状态提示 | 前置任务未完成时，给出合理提示 |

#### 5.2 团队空间

| 功能 | 说明 |
|------|------|
| 依赖关系管理 | Admin/Owner 可为团队任务管理依赖关系 |
| 成员移除 | Owner 可移除团队成员 |
| 主动离开 | Member/Admin 可主动离开团队 |
| 团队解散 | Owner 可解散团队 |
| 副 Owner 管理 | 设置/移除副 Owner |

#### 5.3 组件说明

| 组件 | 说明 |
|------|------|
| `DependencyManager` | 依赖关系管理组件，支持添加/移除依赖、环路检测 |
| `TaskDeleteConfirm` | 任务删除确认组件，展示后继依赖警告 |
| `OwnerTransferModal` | Owner 转让弹窗，支持手动/自动选择继任者 |

### 六、技术实现亮点

#### 6.1 依赖图服务 (DependencyService)

```python
class DependencyService:
    # 图基础接口：获取前置/后继任务
    # DFS 环路检测：含深度防御（MAX_DEPTH=20）
    # 作用域安全校验：个人/团队任务隔离
    # DTO 序列化：前端可消费的依赖树结构
```

#### 6.2 悲观锁机制

```python
# 使用 SELECT FOR UPDATE 锁定任务及前置节点
# 在同一事务内完成验证和状态更新
# 防止并发场景下的状态不一致
```

#### 6.3 幽灵数据过滤

```python
# 自动过滤已解散团队的任务
# 通过 Team.is_active 字段判断
# 确保用户不会看到无效数据
```

---

## 七、版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| 1.0 | 2024-03-31 | Lab1 初始版本，完成基础功能 |
| 1.1 | 2026-04-27 | 合并 develop + newfuction 分支，新增团队协作功能（RBAC）、团队任务管理、统一查询引擎 |
| 1.2 | 2026-04-29 | 注册团队蓝图、补充模型字段、团队 ID 改为 7 位编号、新增 Owner 转让、删除团队、退出团队功能 |
| 2.0 | 2026-05-27 | Lab3 版本，引入任务依赖关系、成员生命周期管理、团队解散、副 Owner 等高级功能 |
