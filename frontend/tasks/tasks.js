import {
    clearAuthSession,
    createTask,
    deleteTask,
    fetchCurrentUser,
    fetchTasks,
    getAccessToken,
    isUnauthorizedError,
    setStoredUser,
    updateTask
} from "../shared/api.js";

// 当前页面内存中的任务列表，用于渲染页面和查找待编辑任务。
let tasks = [];

// 当值为 null 时表示“创建任务”模式；有值时表示“编辑已有任务”模式。
let editingTaskId = null;

/**
 * 当用户未登录、登录态失效或主动退出时，统一跳回登录页。
 */
function redirectToAuth() {
    window.location.replace("../auth/index.html");
}

/**
 * 对任务标题、描述等动态文本做最基础的 HTML 转义，
 * 避免把用户输入直接插入 innerHTML 时产生注入问题。
 */
function escapeHtml(text) {
    return String(text || "").replace(/[&<>]/g, (character) => {
        if (character === "&") {
            return "&amp;";
        }
        if (character === "<") {
            return "&lt;";
        }
        return "&gt;";
    });
}

/**
 * 页面级提示信息：
 * 用于展示“任务已创建”“删除失败”“加载失败”等全局反馈。
 */
function showPageFeedback(message, variant = "info") {
    const element = document.getElementById("page-feedback");
    element.textContent = message;
    element.className = `feedback is-visible feedback-${variant}`;
}

/**
 * 清空页面级提示，避免旧提示长期停留在页面上造成误导。
 */
function clearPageFeedback() {
    const element = document.getElementById("page-feedback");
    element.textContent = "";
    element.className = "feedback feedback-info";
}

/**
 * 弹窗内提示信息：
 * 专门用于表单校验失败或保存任务失败时的错误反馈。
 */
function showFormFeedback(message) {
    const element = document.getElementById("task-form-feedback");
    element.textContent = message;
    element.className = "feedback is-visible feedback-error";
}

/**
 * 在每次打开弹窗或重新提交前清空表单错误。
 */
function clearFormFeedback() {
    const element = document.getElementById("task-form-feedback");
    element.textContent = "";
    element.className = "feedback feedback-error";
}

/**
 * 将后端使用的优先级枚举值转换为更适合页面显示的中文文本。
 */
function getPriorityText(priority) {
    return {
        low: "低",
        medium: "中",
        high: "高"
    }[priority] || priority;
}

/**
 * 将后端状态值映射成页面展示文本。
 */
function getStatusText(status) {
    return {
        pending: "待处理",
        in_progress: "进行中",
        done: "已完成"
    }[status] || status;
}

/**
 * 根据任务状态返回对应的样式类，用于给标签着色。
 */
function getStatusClass(status) {
    return {
        pending: "tag-status-pending",
        in_progress: "tag-status-in-progress",
        done: "tag-status-done"
    }[status] || "tag-status-pending";
}

/**
 * 根据优先级返回对应的样式类。
 */
function getPriorityClass(priority) {
    return {
        high: "tag-priority-high",
        medium: "tag-priority-medium",
        low: "tag-priority-low"
    }[priority] || "tag-priority-medium";
}

/**
 * 统一格式化后端返回的时间字符串。
 * 如果没有时间，则展示“未设置”。
 */
function formatDate(dateString) {
    if (!dateString) {
        return "未设置";
    }
    return new Date(dateString).toLocaleString();
}

/**
 * 将后端 ISO 时间转成 datetime-local 输入框可接受的本地时间格式。
 * 编辑任务时需要把后端时间回填到表单中，所以要做这层转换。
 */
function toDateTimeLocalValue(dateString) {
    if (!dateString) {
        return "";
    }
    const date = new Date(dateString);
    const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return localDate.toISOString().slice(0, 16);
}

/**
 * 将 datetime-local 输入框的值转回后端可识别的 ISO 时间字符串。
 * 如果用户没有填写截止时间，则返回 null。
 */
function toIsoDate(dateTimeLocalValue) {
    if (!dateTimeLocalValue) {
        return null;
    }
    return new Date(dateTimeLocalValue).toISOString();
}

/**
 * 根据最新任务数据重新渲染页面。
 * 这里会同时更新：
 * 1. 任务总数
 * 2. 空状态提示
 * 3. 每个任务卡片的 HTML
 */
function renderTasks(taskList) {
    const container = document.getElementById("task-list");
    document.getElementById("task-count").textContent = String(taskList.length);

    if (taskList.length === 0) {
        container.innerHTML = `
            <div class="panel-card empty-state">
                <strong>还没有任务</strong>
                <span>点击“创建任务”开始录入你的第一条个人任务。</span>
            </div>
        `;
        return;
    }

    // 任务卡片采用模板字符串生成，内容来源于后端返回的任务对象。
    container.innerHTML = taskList.map((task) => `
        <article class="panel-card task-card" data-task-id="${task.id}">
            <div class="task-card-header">
                <div>
                    <h2 class="task-card-title">${escapeHtml(task.title)}</h2>
                    <p class="task-description">${escapeHtml(task.description || "暂无描述")}</p>
                </div>
                <div class="task-card-tags">
                    <span class="tag ${getStatusClass(task.status)}">${getStatusText(task.status)}</span>
                    <span class="tag ${getPriorityClass(task.priority)}">${getPriorityText(task.priority)}</span>
                </div>
            </div>
            <div class="task-card-meta">
                <div class="task-meta-item">
                    <strong>截止时间</strong>
                    <span>${formatDate(task.deadline)}</span>
                </div>
                <div class="task-meta-item">
                    <strong>创建时间</strong>
                    <span>${formatDate(task.created_at)}</span>
                </div>
                <div class="task-meta-item">
                    <strong>更新时间</strong>
                    <span>${formatDate(task.updated_at)}</span>
                </div>
            </div>
            <div class="task-card-actions">
                <button class="btn-secondary" type="button" data-action="edit" data-task-id="${task.id}">
                    编辑
                </button>
                <button class="btn-danger" type="button" data-action="delete" data-task-id="${task.id}">
                    删除
                </button>
            </div>
        </article>
    `).join("");
}

/**
 * 打开任务弹窗。
 * - task 为空：创建模式
 * - task 不为空：编辑模式，并将原任务数据回填到表单中
 */
function openTaskModal(task = null) {
    const modal = document.getElementById("task-modal");
    const form = document.getElementById("task-form");
    const titleElement = document.getElementById("modal-title");

    form.reset();
    clearFormFeedback();

    if (task) {
        editingTaskId = task.id;
        titleElement.textContent = "编辑任务";
        document.getElementById("task-title").value = task.title;
        document.getElementById("task-description").value = task.description || "";
        document.getElementById("task-status").value = task.status;
        document.getElementById("task-priority").value = task.priority;
        document.getElementById("task-deadline").value = toDateTimeLocalValue(task.deadline);
    } else {
        editingTaskId = null;
        titleElement.textContent = "创建任务";
    }

    modal.classList.add("is-visible");
    modal.setAttribute("aria-hidden", "false");
}

/**
 * 关闭任务弹窗，并恢复默认状态。
 */
function closeTaskModal() {
    editingTaskId = null;
    clearFormFeedback();
    document.getElementById("task-form").reset();
    const modal = document.getElementById("task-modal");
    modal.classList.remove("is-visible");
    modal.setAttribute("aria-hidden", "true");
}

/**
 * 页面初始化时先确认登录态是否有效。
 * - 没有 token：直接跳回登录页
 * - token 失效：清空本地登录态并跳回登录页
 * - token 有效：拿到用户信息并显示用户名
 */
async function ensureAuthenticatedUser() {
    if (!getAccessToken()) {
        redirectToAuth();
        return false;
    }

    try {
        const user = await fetchCurrentUser();
        setStoredUser(user);
        document.getElementById("username-display").textContent = user.username;
        return true;
    } catch (error) {
        clearAuthSession();
        redirectToAuth();
        return false;
    }
}

/**
 * 从后端拉取当前用户的任务列表，并刷新页面显示。
 */
async function loadTasks() {
    clearPageFeedback();
    try {
        tasks = await fetchTasks();
        renderTasks(tasks);
    } catch (error) {
        if (isUnauthorizedError(error)) {
            clearAuthSession();
            redirectToAuth();
            return;
        }
        showPageFeedback(error.message || "任务加载失败，请稍后重试。", "error");
    }
}

/**
 * 处理任务表单提交。
 * 这个函数同时负责：
 * - 创建新任务
 * - 更新已有任务
 */
async function handleTaskFormSubmit(event) {
    event.preventDefault();
    clearFormFeedback();

    // 标题是当前页面唯一的前端必填校验项。
    const title = document.getElementById("task-title").value.trim();
    if (!title) {
        showFormFeedback("标题不能为空");
        return;
    }

    // 把表单里的值整理成后端接口需要的结构。
    const taskData = {
        title,
        description: document.getElementById("task-description").value.trim(),
        status: document.getElementById("task-status").value,
        priority: document.getElementById("task-priority").value,
        deadline: toIsoDate(document.getElementById("task-deadline").value)
    };

    try {
        // editingTaskId 是否为空决定当前是“新建”还是“编辑”。
        if (editingTaskId) {
            await updateTask(editingTaskId, taskData);
            showPageFeedback("任务已更新。", "success");
        } else {
            await createTask(taskData);
            showPageFeedback("任务已创建。", "success");
        }
        closeTaskModal();
        await loadTasks();
    } catch (error) {
        if (isUnauthorizedError(error)) {
            clearAuthSession();
            redirectToAuth();
            return;
        }
        showFormFeedback(error.message || "保存任务失败");
    }
}

/**
 * 使用事件委托处理任务卡片中的编辑和删除按钮。
 * 这样渲染新任务列表后不需要给每个按钮重新单独绑定监听器。
 */
async function handleTaskListClick(event) {
    const button = event.target.closest("[data-action]");
    if (!button) {
        return;
    }

    const taskId = Number(button.dataset.taskId);
    const task = tasks.find((item) => item.id === taskId);
    if (!task) {
        return;
    }

    if (button.dataset.action === "edit") {
        openTaskModal(task);
        return;
    }

    // 删除操作增加二次确认，避免误删。
    if (!window.confirm(`确定删除任务“${task.title}”吗？`)) {
        return;
    }

    try {
        await deleteTask(taskId);
        showPageFeedback("任务已删除。", "success");
        await loadTasks();
    } catch (error) {
        if (isUnauthorizedError(error)) {
            clearAuthSession();
            redirectToAuth();
            return;
        }
        showPageFeedback(error.message || "删除任务失败", "error");
    }
}

/**
 * 退出登录时清空本地登录信息，并回到登录页。
 */
function logout() {
    clearAuthSession();
    redirectToAuth();
}

/**
 * 集中绑定所有页面事件，避免把事件注册分散在各个函数里。
 */
function bindEvents() {
    document.getElementById("refresh-btn").addEventListener("click", loadTasks);
    document.getElementById("logout-btn").addEventListener("click", logout);
    document.getElementById("create-task-btn").addEventListener("click", () => openTaskModal());
    document.getElementById("close-modal-btn").addEventListener("click", closeTaskModal);
    document.getElementById("cancel-modal-btn").addEventListener("click", closeTaskModal);
    document.getElementById("task-form").addEventListener("submit", handleTaskFormSubmit);
    document.getElementById("task-list").addEventListener("click", handleTaskListClick);
    window.addEventListener("click", (event) => {
        if (event.target.id === "task-modal") {
            closeTaskModal();
        }
    });
}

/**
 * 页面入口：
 * 1. 绑定事件
 * 2. 校验登录态
 * 3. 拉取并渲染任务列表
 */
document.addEventListener("DOMContentLoaded", async () => {
    bindEvents();
    const isAuthed = await ensureAuthenticatedUser();
    if (isAuthed) {
        await loadTasks();
    }
});
