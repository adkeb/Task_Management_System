# 任务管理系统 - Lab1

## 项目概述

一个前后端分离的任务管理系统，完成 Lab1 要求的最小可运行版本。系统支持用户注册、登录和个人任务管理，实现了完整的认证授权机制和任务 CRUD 功能。

## 技术栈

### 后端


### 前端
- **框架**: React 19 + Vite
- **路由**: React Router DOM
- **HTTP 客户端**: Axios
- **样式**: TailwindCSS
- **图标**: Lucide React

## 项目结构

```
Task_Management_System/
├── backend/                    # 后端服务
│   ├── api/                    # API 接口层
│   │   ├── auth.py            # 认证接口（注册/登录/me）
│   │   ├── tags.py            # 标签管理接口
│   │   ├── tasks.py           # 任务 CRUD 接口
│   │   ├── users.py           # 用户资料管理接口
│   ├── db/                     # 数据库层
│   │   ├── database.py        # SQLAlchemy 实例
│   │   ├── models.py          # User/Task/Tag 模型
│   │   └── init_db.py         # 数据库初始化
│   ├── utils/                  # 工具层
│   │   ├── constants.py       # 常量定义
│   │   └── validators.py      # 字段验证器
│   ├── app.py                  # Flask 应用入口
│   ├── config.py               # 配置文件
│   └── requirements.txt        # Python 依赖
│
├── frontend/merged/            # 前端应用
│   ├── src/
│   │   ├── api/               # API 调用模块
│   │   │   ├── request.js     # Axios 实例（含拦截器）
│   │   │   ├── auth.js        # 认证 API
│   │   │   ├── tasks.js       # 任务 API
│   │   │   └── const.js       # 常量定义
│   │   │   ├── tags.js        # 标签相关 API
│   │   │   └── users.js       # 用户资料 API
│   │   ├── pages/             # 页面组件
│   │   │   ├── Login.jsx      # 登录页面
│   │   │   ├── Register.jsx   # 注册页面
│   │   │   ├── TasksPage.jsx  # 任务列表主页
│   │   │   ├── PanoramaPage.jsx # 任务全景视图页
│   │   │   └── ProfilePage.jsx # 个人信息主页
│   │   ├── components/        # 公共组件
│   │   │   └── ProtectedRoute.jsx  # 路由守卫
│   │   │   ...                   # 更多任务管理页面组件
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
pip3 install -r requirements.txt

# 初始化数据库
python3 db/init_db.py

# 启动服务
python3 app.py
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

### 2.2 任务接口 (`/api/tasks`)

| 方法 | 端点 | 说明 | 认证 | 请求体 |
|------|------|------|------|--------|
| GET | `/` | 获取任务列表 | ✅ | - |
| POST | `/` | 创建任务 | ✅ | `{title, description, status, priority, deadline}` |
| GET | `/<id>` | 获取任务详情 | ✅ | - |
| PUT | `/<id>` | 更新任务 | ✅ | `{title, description, status, priority, deadline}` |
| DELETE | `/<id>` | 删除任务 | ✅ | - |

### 2.3 数据模型设计

#### User 模型
{
    id: int,                    # 主键
    username: str,              # 唯一，20位限制，必填
    password_hash: str,         # 哈希存储，128位限制
    nickname: str,              # 昵称，20位限制
    avatar_url: str,            # 头像路径或 Base64（Text 类型），默认 '/default-avatar.jpg'
    bio: str,                   # 个人简介，200位限制，有默认值
    created_at: datetime,       # 创建时间，默认为 UTC 
    tags: list[Tag],            # 关联的标签列表（级联删除）
    tasks: list[Task]           # 关联的任务列表（级联删除）
}


#### Task 模型
{
    id: int,                    # 主键
    title: str,                 # 标题，100字符限制，必填
    description: str,           # 详细描述（Text 类型）
    status: str,                # 状态，默认 'pending'
    priority: str,              # 优先级，默认 'medium'
    deadline: datetime,         # 截止时间（可选）
    created_at: datetime,       # 创建时间，默认为 UTC
    updated_at: datetime,       # 最后更新时间（自动触发更新）
    user_id: int,               # 外键，关联 users.id
    tag_id: int,                # 外键，关联 tags.id（删除标签时置空）
    is_overdue: bool            # 动态字段：基于当前 UTC 时间判定是否过期
}

#### Tag 模型
{
    id: int,                    # 主键
    name: str,                  # 标签名，20字符限制，必填
    color: str,                 # 十六进制颜色值，默认 DEFAULT_TAG_COLOR
    user_id: int,               # 外键，关联 users.id
    # 约束：同一个 user_id 下 name 必须唯一
}

---

## 三、数据库仓库设计


## 四、前端登录页面设计

### 4.1 页面概述

登录页面提供用户身份认证入口，支持新用户注册和已有用户登录。

### 4.2 路由配置

```jsx
// 公开路由
<Route path="/login" element={<Login />} />
<Route path="/register" element={<Register />} />

// 受保护路由（需登录）
<Route path="/tasks" element={
  <ProtectedRoute>
    <Task />
  </ProtectedRoute>
} />
```

### 4.3 核心功能

| 功能 | 说明 |
|------|------|
| 用户登录 | 用户名 + 密码，成功后存储 token 并跳转 |
| 用户注册 | 表单验证 + 提交注册，成功后跳转登录 |
| 表单验证 | 实时验证用户名/密码格式 |
| 错误提示 | 统一的错误消息展示 |
| 路由守卫 | 未登录访问受保护页面自动跳转登录 |

### 4.4 表单验证规则

```javascript
// 用户名：4-20位字母/数字/下划线
const USERNAME_REGEX = /^[a-zA-Z0-9_]{4,20}$/;

// 密码：6-64位，必须包含字母和数字
const PASSWORD_REGEX = /^(?=.*[a-zA-Z])(?=.*\d).{6,64}$/;
```

### 4.5 登录流程

```
用户输入凭证
    ↓
前端格式验证
    ↓
调用 POST /api/auth/login
    ↓
后端验证 → 失败 → 显示错误提示
    ↓ 成功
存储 token 到 localStorage
    ↓
跳转到 /tasks 任务页面
```

### 4.6 Token 管理

- **存储位置**: `localStorage`
- **自动注入**: Axios 请求拦截器自动添加 `Authorization` 头
- **过期处理**: 401 响应自动清除 token 并跳转登录页

---

## 五、前端任务页面设计

### 5.1 页面概述

任务管理页面是系统的核心功能界面，提供任务的完整生命周期管理。

### 5.2 功能清单

| 功能 | 说明 |
|------|------|
| 任务列表 | 卡片式布局，展示所有任务 |
| 创建任务 | 模态框表单，支持标题、描述、状态、优先级、截止时间、标签 |
| 编辑任务 | 模态框回填数据，支持修改 |
| 删除任务 | 确认弹窗，防止误删 |
| 全景视图 | 展示任务分布及总体统计数据 |
| 任务分页 | 卡片式布局确保大数据量下的页面性能 |
| 管理模式 | 在列表直接编辑任务或批量删除 |
| 自定义标签 | 支持为任务分配颜色标签 |
| 过滤排序 | 提供基于状态、优先级、标签及时间的实时筛选 |
| 个人信息管理 |支持用户修改昵称、头像及个人简介 |

### 5.3 状态/优先级映射

**任务状态**:

| 后端值 | 显示文本 | 样式 |
|--------|----------|------|
| `pending` | 待处理 | 黄色标签 |
| `in_progress` | 进行中 | 蓝色标签 |
| `done` | 已完成 | 绿色标签 |

**任务优先级**:

| 后端值 | 显示文本 | 样式 |
|--------|----------|------|
| `low` | 低 | 绿色标签 |
| `medium` | 中 | 蓝色标签 |
| `high` | 高 | 红色标签 |

### 5.4 API 调用封装

```javascript
// 请求拦截器自动注入 token
service.interceptors.request.use((config) => {
    const token = localStorage.getItem('token');
    if (token) {
        config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
});

// 响应拦截器统一错误处理
service.interceptors.response.use(
    (response) => response.data,
    (error) => {
        const message = error.response?.data?.message || '网络繁忙';
        return Promise.reject({ message, status: error.response?.status });
    }
);
```

### 5.5 数据流程

```
页面加载
    ↓
检查 localStorage 是否有 token
    ↓ 无 token
跳转登录页
    ↓ 有 token
调用 GET /api/auth/me 获取用户信息
    ↓
调用 GET /api/tasks 获取任务列表
    ↓
渲染任务卡片
    ↓
用户操作 → 调用对应 API → 刷新列表
```

### 5.6 安全措施

- **XSS 防护**: 动态内容使用 `textContent` 或 React 自动转义
- **认证保护**: 所有任务操作需要有效 token
- **数据隔离**: 后端验证用户只能访问自己的任务
- **401 处理**: Token 过期自动清除并跳转登录

---

## 六、版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| 1.0 | 2024-03-31 | Lab1 初始版本，完成基础功能 |