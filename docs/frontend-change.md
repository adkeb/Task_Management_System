# Claude Code 前端联调报告 — Lab4 操作日志展示

## 1. 变动文件清单

| 文件 | 改动类型 | 说明 |
|------|----------|------|
| `src/api/const.js` | 修改 | `HTTP_STATUS` 新增 `FORBIDDEN: 403` |
| `src/api/tasks.js` | 新增 | 末尾新增 `getTaskLogsApi(taskId)` |
| `src/api/teams.js` | 新增 | 末尾新增 `getTeamTaskLogsApi(teamCode, taskId)` |
| `src/constants/index.js` | 新增 | 新增 `LOG_TYPE_DISPLAY` 常量映射 |
| `src/components/TaskModal.jsx` | 修改 | 新增日志拉取 useEffect + 条件渲染 UI |
| `src/pages/TeamSpacePage.jsx` | 修改 | 向 TaskModal 传入 `teamCode={teamId}` |

## 2. 前端防御性逻辑审查

### 403 无权限优雅拦截

```js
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
```

- 用 `HTTP_STATUS` 常量判断，不硬编码数字
- 403 时提示"无权查看"，不暴露内部信息
- 404 时提示资源缺失
- 兜底 catch 所有未预期错误，防止 Promise 未捕获异常

### "暂无操作记录"空检查

```jsx
{!logsLoading && !logsError && logs.length === 0 && (
    <p className="text-sm text-gray-400 py-4 text-center">暂无操作记录</p>
)}
```

- 仅在非加载、无错误且日志数组为空时展示
- 后端返回空数组 `[]` 即为正常情况（新创建的任务）

### 加载态处理

```jsx
{logsLoading && (
    <p className="text-sm text-gray-400 py-4 text-center">加载中...</p>
)}
```

### 权限边界

- 日志区域仅在 `mode === 'view'` 时渲染（创建/编辑模式不显示）
- `useEffect` 在 `mode !== 'view' || !task?.id` 时提前 return，避免无效请求
- 团队任务 vs 个人任务根据 `isTeamTask` prop 自动选择正确的 API

## 3. 接口联调确认

- **个人任务日志接口** (`GET /api/tasks/<id>/logs`)：API 函数 `getTaskLogsApi` 已封装，在 `TasksPage` 中 `isTeamTask=false` 时自动调用
- **团队任务日志接口** (`GET /api/teams/<code>/tasks/<id>/logs`)：API 函数 `getTeamTaskLogsApi` 已封装，在 `TeamSpacePage` 中 `isTeamTask=true` + `teamCode` 时自动调用
- **字段绑定**：`actor_name`、`content`、`created_at`、`log_type` 已分别渲染到 UI 对应位置
- **日志类型映射**：`LOG_TYPE_DISPLAY` 常量将 `CREATE`/`UPDATE_STATUS`/`UPDATE_INFO`/`DEPENDENCY_CHANGE` 映射为中文
- **时间格式化**：复用 `formatFullTime()` 保持与系统其他时间展示一致

## 4. 待验证事项（需启动后端联调确认）

以下事项需要在本地启动后端后通过浏览器实际验证，因本环境仅完成代码编写和编译检查：

1. 个人任务详情页：查看已有日志/无日志时的展示
2. 团队任务详情页：同上
3. 越权场景：用一个已被移出团队的用户访问团队任务日志，确认收到"无权查看"提示
4. 个人任务被其他用户访问日志，确认 403 拦截

## 5. 编码规范自检

| 检查项 | 状态 |
|--------|------|
| 标识符小驼峰命名 | 通过 |
| API 函数以 `Api` 结尾 | 通过 |
| 常量使用 `HTTP_STATUS` 而非硬编码 | 通过 |
| 日志类型使用 `LOG_TYPE_DISPLAY` 常量映射 | 通过 |
| 复用 `formatFullTime()` | 通过 |
| 无魔法数字/字符串 | 通过 |
| 编译通过（`vite build` exit 0） | 通过 |
