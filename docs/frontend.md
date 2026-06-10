# Lab4 前端开发规约（已审核，对齐本地代码）

## 1. 目标描述

在 Lab3 前端基础上进行 **Lab4 操作日志展示功能** 的增量开发。核心任务是在 `TaskModal` 详情视图底部新增日志时间线区域，拉取并渲染当前任务的操作日志历史。

后端已实现两个日志查询端点（见 `docs/lab4-frontend-handoff.md`）：
- `GET /api/tasks/<task_id>/logs` — 个人任务日志
- `GET /api/teams/<team_code>/tasks/<task_id>/logs` — 团队任务日志

---

## 2. 前端核心交互与防御约束

### 2.1 兜底状态拦截原则 (No Blank Screen)

- **硬性要求：** 绝不允许因数据为空或接口报错导致页面卡死、空白。
- **实现：**
  1. **空数据兜底**：后端返回空数组 `[]` 时，展示 **"暂无操作记录"**。
  2. **加载中状态**：请求未返回前展示 loading 指示器。
  3. **错误兜底**：接口报错时展示具体错误提示，不抛未捕获异常。

### 2.2 后端错误码防御原则

- **403 Forbidden**：当前用户无权查看（非本人个人任务 / 已离开团队），展示 **"您无权查看此任务的操作日志"**。
- **404 Not Found**：任务不存在或已删除，展示合理提示。
- 错误信息从 `error.response.data.error` 提取（与 `request.js` 响应拦截器对齐）。
- 复用项目已有的 `HTTP_STATUS` 常量（`src/api/const.js`）判断状态码，**不硬编码数字**。

### 2.3 数据展示整洁原则

- **排序**：后端已按时间倒序返回，前端保持此顺序（最新在上）。
- **格式**：`[操作时间] 操作人 — 变更内容`，让用户看懂"谁在什么时候做了什么"。
- **时间格式化**：复用项目已有的 `formatFullTime()`（`src/utils/time.js`）。

---

## 3. 分步执行指南

### Step 1: 新增 API 请求函数

**文件 1** — `src/api/tasks.js`（末尾追加）：

```js
export const getTaskLogsApi = (taskId) => {
  return request({
    url: `/tasks/${taskId}/logs`,
    method: 'get'
  });
};
```

> 命名遵循项目既有规范：所有 API 函数统一使用 `XxxApi` 后缀（参考同文件中的 `getTaskDetailApi`、`createTaskApi` 等）。

**文件 2** — `src/api/teams.js`（末尾追加）：

```js
export function getTeamTaskLogsApi(teamCode, taskId) {
  return request.get(`/teams/${teamCode}/tasks/${taskId}/logs`);
}
```

> 命名遵循 `teams.js` 既有风格：使用 `function` 声明 + `request.get` 链式调用（参考同文件中的 `getTeamTaskDependencies`）。

---

### Step 2: 新增日志类型常量映射

**文件** — `src/constants/index.js`：

在现有 `TASK_STATUS_LABELS`、`TASK_PRIORITY_LABELS` 附近追加：

```js
export const LOG_TYPE_DISPLAY = {
  CREATE: '创建任务',
  UPDATE_STATUS: '状态变更',
  UPDATE_INFO: '信息修改',
  DEPENDENCY_CHANGE: '依赖变更',
};
```

> 命名遵循项目既有规范：使用 `_DISPLAY` 后缀（区别于 `_LABELS`，因为日志类型是枚举字符串而非状态键值对）。当前阶段实际出现的类型只有 `CREATE` 和 `UPDATE_STATUS`，另两种为后续扩展预留。

---

### Step 3: 改造 TaskModal 组件

**文件** — `src/components/TaskModal.jsx`：

#### 3.1 新增 imports

在现有 import 区域追加：

```js
import { HTTP_STATUS } from '../api/const';
import { getTaskLogsApi } from '../api/tasks';
import { getTeamTaskLogsApi } from '../api/teams';
import { LOG_TYPE_DISPLAY } from '../constants/index';
```

#### 3.2 在组件函数体内新增日志相关状态与副作用

需要新增三个 prop 参数（在组件解构参数中追加）：

```
teamCode = null,  // 团队任务时需要，用于调用团队日志 API
```

在现有状态声明区域（`const [isShaking, setIsShaking]` 附近）追加：

```js
const [logs, setLogs] = useState([]);
const [logsLoading, setLogsLoading] = useState(false);
const [logsError, setLogsError] = useState('');
```

新增 `useEffect`：当处于查看模式 (`mode === 'view'`) 且有 task.id 时拉取日志：

```js
useEffect(() => {
  if (mode !== 'view' || !task?.id) return;

  const fetchLogs = isTeamTask
    ? () => getTeamTaskLogsApi(teamCode, task.id)
    : () => getTaskLogsApi(task.id);

  setLogsLoading(true);
  setLogsError('');
  fetchLogs()
    .then(data => {
      setLogs(Array.isArray(data) ? data : []);
    })
    .catch(err => {
      if (err.status === HTTP_STATUS.FORBIDDEN) {
        setLogsError('您无权查看此任务的操作日志');
      } else if (err.status === HTTP_STATUS.NOT_FOUND) {
        setLogsError('任务不存在或已被删除');
      } else {
        setLogsError(err.message || '加载操作日志失败');
      }
      setLogs([]);
    })
    .finally(() => setLogsLoading(false));
}, [mode, task?.id, isTeamTask, teamCode]);
```

#### 3.3 在 JSX 中新增日志渲染区域

在依赖关系面板之后、底部按钮之前，插入：

```jsx
{/* 操作日志区域（仅查看模式） */}
{isView && (
  <div className="border-t border-gray-100 pt-4 mt-2">
    <h4 className="text-sm font-bold text-gray-500 mb-3 flex items-center gap-1">
      <Clock size={14} />
      操作日志
    </h4>

    {logsLoading && (
      <p className="text-sm text-gray-400 py-4 text-center">加载中...</p>
    )}

    {logsError && (
      <p className="text-sm text-red-500 bg-red-50 rounded-lg px-3 py-2">{logsError}</p>
    )}

    {!logsLoading && !logsError && logs.length === 0 && (
      <p className="text-sm text-gray-400 py-4 text-center">暂无操作记录</p>
    )}

    {!logsLoading && !logsError && logs.length > 0 && (
      <ul className="space-y-2 max-h-48 overflow-y-auto">
        {logs.map(log => (
          <li key={log.id} className="flex items-start gap-3 text-xs py-2 border-b border-gray-50 last:border-0">
            <span className="text-gray-400 whitespace-nowrap">{formatFullTime(log.created_at)}</span>
            <span className="font-medium text-gray-600 min-w-0">{log.actor_name}</span>
            <span className="bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded whitespace-nowrap">
              {LOG_TYPE_DISPLAY[log.log_type] || log.log_type}
            </span>
            <span className="text-gray-500 break-all">{log.content}</span>
          </li>
        ))}
      </ul>
    )}
  </div>
)}
```

> `Clock` icon 已在现有 import 中引入，无需额外导入。

#### 3.4 确保调用方传入 `teamCode`

**文件** — `src/pages/TeamSpacePage.jsx`：

在 `<TaskModal ...>` 的 props 中追加 `teamCode={team.code}`（或当前代码中实际持有的 team 标识符变量名）。

**文件** — `src/pages/TasksPage.jsx`：

个人任务场景无需传 `teamCode`，`isTeamTask` 默认为 `false`，将自动走个人日志 API。

---

### Step 4: 联调验证与审计报告

完成上述代码修改后，按以下结构将联调报告写入 `docs/frontend-change.md`：

```markdown
## Claude Code 前端联调报告

### 1. 变动文件清单
- `src/api/tasks.js` — 新增 getTaskLogsApi
- `src/api/teams.js` — 新增 getTeamTaskLogsApi
- `src/constants/index.js` — 新增 LOG_TYPE_DISPLAY
- `src/components/TaskModal.jsx` — 新增日志拉取与渲染逻辑
- `src/pages/TeamSpacePage.jsx` — 传入 teamCode prop

### 2. 前端防御性逻辑审查
- **403 无权限处理**：[贴出 catch 块中 HTTP_STATUS.FORBIDDEN 的判断代码]
- **空日志兜底**：[贴出 logs.length === 0 时"暂无操作记录"的渲染代码]
- **加载态处理**：[贴出 loading 状态渲染代码]

### 3. 接口联调确认
- 是否成功连接后端个人任务日志接口？（是/否）
- 是否成功连接后端团队任务日志接口？（是/否）
- 接口返回字段（actor_name, content, created_at, log_type）是否正确渲染？（是/否）
- 403 越权场景是否正确提示？（是/否）
- 空日志任务是否正确展示"暂无操作记录"？（是/否）
```

---

## 4. 编码规范对照（与项目既有代码对齐）

| 规范项 | 要求 | 本项目对应实例 |
|--------|------|---------------|
| 文件名 | 小驼峰或语义明确 | `tasks.js`, `teams.js`, `TaskModal.jsx` |
| API 函数命名 | `xxxApi` 后缀 | `getTaskDetailApi`, `createTaskApi` |
| 常量命名 | 大写蛇形 + `_LABELS`/`_DISPLAY` 后缀 | `TASK_STATUS_LABELS`, `LOG_TYPE_DISPLAY` |
| 组件 Prop | 小驼峰 | `isTeamTask`, `teamCode` |
| 状态码判断 | 使用 `HTTP_STATUS` 常量 | `HTTP_STATUS.FORBIDDEN` |
| 时间格式化 | 复用 `formatFullTime()` | `src/utils/time.js` |
| Commit 格式 | `feat: 中文描述` | `feat: 新增任务日志时间线组件` |

---

## 5. 注意事项

1. **不信任前端传身份** — 后端已从 JWT 提取操作人，前端无需也不应传 `actor_id`。
2. **日志区域仅在查看模式显示** — 创建/编辑模式下日志区域不应渲染。
3. **日志区域不出现在创建模式** — `mode !== 'view'` 时整个 useEffect 提前 return。
4. **`HTTP_STATUS` 中需补充 403** — 当前 `const.js` 中 `HTTP_STATUS` 未定义 403，需追加 `FORBIDDEN: 403`。
5. **个人任务页面无需传 `teamCode`** — `isTeamTask` 默认为 `false`，自动调用个人日志 API。
