# 任务管理模块 (frontend/tasks)

## 模块概述
本模块负责任务管理系统的前端任务界面，提供用户个人任务的完整管理功能。

## 维护者
- **负责人**：徐洋
- **模块职责**：任务管理前端界面开发

## 功能清单
- ✅ 用户认证检查（未登录自动跳转）
- ✅ 任务列表展示（卡片式布局）
- ✅ 创建任务（模态框表单）
- ✅ 编辑任务
- ✅ 删除任务（带确认弹窗）
- ✅ 刷新任务列表
- ✅ 任务总数统计
- ✅ 状态/优先级标签样式
- ✅ 时间格式化显示
- ✅ 空状态提示
- ✅ 当前用户信息展示
- ✅ 退出登录

## 目录结构
```
frontend/tasks/
├── index.html      # 任务管理页面结构
├── tasks.css       # 任务页面专属样式
├── tasks.js        # 任务管理核心逻辑
└── README.md       # 本文件
```

## 文件说明

### `index.html`
任务管理页的页面结构文件，包含：
- 页面标题和当前用户显示区域
- 刷新按钮、退出登录按钮
- 创建任务按钮
- 任务列表容器
- 创建/编辑任务使用的弹窗表单
- 依赖共享样式和本模块专属样式

### `tasks.css`
任务页专属样式文件，负责：
- 页面头部布局
- 用户信息卡片样式
- 任务卡片样式
- 状态和优先级标签样式
- 弹窗表单布局
- 移动端响应式布局

### `tasks.js`
任务页核心逻辑文件，主要职责：
- 检查登录状态，未登录跳转登录页
- 调用后端接口获取用户信息和任务列表
- 渲染任务列表
- 打开/关闭创建/编辑任务弹窗
- 处理任务创建、编辑、删除操作
- 处理退出登录
- 错误处理和用户提示

## 依赖说明

### 共享模块依赖
本模块依赖 `../shared/` 目录下的公共文件：

| 文件 | 用途 | 状态 |
|------|------|------|
| `../shared/common.css` | 基础样式、CSS变量、按钮样式、模态框样式 | ✅ 必需 |
| `../shared/api.js` | API调用模块 | ✅ 必需 |

**API模块需要的函数：**
```javascript
// 认证相关
getAccessToken()           // 获取存储的token
setStoredUser(user)        // 存储用户信息
clearAuthSession()         // 清除登录态
isUnauthorizedError(error) // 判断是否为401错误

// API请求
fetchCurrentUser()         // 获取当前用户信息
fetchTasks()               // 获取任务列表
createTask(taskData)       // 创建任务
updateTask(id, taskData)   // 更新任务
deleteTask(id)             // 删除任务
```

### 后端API依赖
本模块调用的后端接口：

| 接口 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/auth/me` | GET | 获取当前用户信息 | ✅ |
| `/api/tasks` | GET | 获取任务列表 | ✅ |
| `/api/tasks` | POST | 创建任务 | ✅ |
| `/api/tasks/<id>` | PUT | 更新任务 | ✅ |
| `/api/tasks/<id>` | DELETE | 删除任务 | ✅ |

## 页面交互流程
1. 用户进入任务页
2. `tasks.js` 检查本地是否有登录 token
3. 无 token → 跳回登录页
4. 有 token → 调用 `/api/auth/me` 获取用户信息
5. 调用 `/api/tasks` 获取任务列表并渲染
6. 用户可进行创建/编辑/删除等操作
7. 点击退出登录 → 清除本地登录态 → 跳回登录页

## 状态/优先级映射

### 任务状态
| 后端值 | 显示文本 | 样式类 |
|--------|----------|--------|
| `pending` | 待处理 | `tag-status-pending` |
| `in_progress` | 进行中 | `tag-status-in-progress` |
| `done` | 已完成 | `tag-status-done` |

### 任务优先级
| 后端值 | 显示文本 | 样式类 |
|--------|----------|--------|
| `low` | 低 | `tag-priority-low` |
| `medium` | 中 | `tag-priority-medium` |
| `high` | 高 | `tag-priority-high` |

## 开发说明

### CSS 变量依赖
本模块使用 `../shared/common.css` 中定义的 CSS 变量：
```css
--accent-color      /* 强调色 */
--surface-muted     /* 浅色背景 */
--text-secondary    /* 次要文字颜色 */
--radius-small      /* 小圆角 */
--radius-medium     /* 中圆角 */
```

### 事件处理机制
采用事件委托处理动态生成的按钮：
- `data-action="edit"` - 编辑任务
- `data-action="delete"` - 删除任务

### 代码质量
- ✅ JSDoc 注释
- ✅ HTML 转义防止 XSS
- ✅ 完善的错误处理（401自动跳转）
- ✅ 响应式设计

## 测试说明
启动后端服务后，访问 `http://localhost:5000/frontend/tasks/index.html` 进行测试。

## 更新日志
| 日期 | 版本 | 说明 | 作者 |
|------|------|------|------|
| 2024-03-31 | 1.0 | 初始版本，完成任务管理全部功能 | 成员4 |