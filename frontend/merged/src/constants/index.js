export const TAG_CONFIG = {
    MAX_COUNT: 10,
    DEFAULT_NAME: "无标签",
    DEFAULT_NEW_COLOR: "#3b82f6",
    DEFAULT_COLOR: "#94a3b8",
};

export const USER_CONFIG = {
    MAX_NICKNAME_LENGTH: 20,
    MAX_BIO_LENGTH: 200,
};

export const TASK_CONFIG = {
    DEFAULT_STATUS: "pending",
    DEFAULT_PRIORITY: "medium",
    MAX_DESCRIPTION_LENGTH: 500,
    MAX_TITLE_LENGTH: 100,
}

// 任务状态常量
export const TASK_STATUS = {
  PENDING: 'pending',
  IN_PROGRESS: 'in_progress',
  DONE: 'done',
};

export const TASK_STATUS_LABELS = {
  [TASK_STATUS.PENDING]: '待处理',
  [TASK_STATUS.IN_PROGRESS]: '进行中',
  [TASK_STATUS.DONE]: '已完成',
};

export const TASK_STATUS_COLORS = {
  [TASK_STATUS.PENDING]: '#f59e0b',
  [TASK_STATUS.IN_PROGRESS]: '#3b82f6',
  [TASK_STATUS.DONE]: '#10b981',
};

// 任务优先级常量
export const TASK_PRIORITY = {
  HIGH: 'high',
  MEDIUM: 'medium',
  LOW: 'low',
};

export const TASK_PRIORITY_LABELS = {
  [TASK_PRIORITY.HIGH]: '高',
  [TASK_PRIORITY.MEDIUM]: '中',
  [TASK_PRIORITY.LOW]: '低',
};

export const TASK_PRIORITY_COLORS = {
  [TASK_PRIORITY.HIGH]: '#ef4444',
  [TASK_PRIORITY.MEDIUM]: '#f59e0b',
  [TASK_PRIORITY.LOW]: '#10b981',
};

// 特殊系统标签
export const SPECIAL_TAGS = {
  ORPHAN_DEPENDENCY: '失前置',
  PENDING_REASSIGN: '待分配',
  DISSOLVED_TEAM: '解散团队任务',
};

// 团队角色
export const TEAM_ROLE = {
  OWNER: 'owner',
  ADMIN: 'admin',
  MEMBER: 'member',
};

export const LOG_TYPE_DISPLAY = {
  CREATE: '创建任务',
  UPDATE_STATUS: '状态变更',
  UPDATE_INFO: '信息修改',
  DEPENDENCY_CHANGE: '依赖变更',
};

// 辅助函数
export const getTaskStatusStyle = (status) => {
  return {
    label: TASK_STATUS_LABELS[status] || status,
    color: TASK_STATUS_COLORS[status] || '#6b7280',
  };
};

export const getTaskPriorityStyle = (priority) => {
  return {
    label: TASK_PRIORITY_LABELS[priority] || priority,
    color: TASK_PRIORITY_COLORS[priority] || '#6b7280',
  };
};