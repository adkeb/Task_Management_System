import request from './request';
import { PAGE_CONFIG } from './const';

/**
 * 创建新任务
 * @param {Object} taskData - 任务详情 {title, description, status, priority, deadline}
 * @returns {Promise}
 */
export const createTaskApi = (taskData) => {
  // Header 中的 Authorization 会由 request.js 拦截器自动注入 Token
  return request({
    url: '/tasks',
    method: 'post',
    data: taskData
  });
};

/**
 * 获取任务列表（支持分页、筛选、排序）
 * @param {Object} params - 包含 page, size, tag_id, sort_by, order 的对象
 */
export const getTasksApi = (params) => {
  return request({
    url: '/tasks',
    method: 'get',
    params: params // Axios 自动将对象转换为查询字符串 ?tag_id=1&sort_by=priority
  });
};

/**
 * 更新任务
 * @param {number} id 任务ID
 * @param {Object} data 更新的数据
 */
export const updateTaskApi = (id, data) => {
  return request({
    url: `/tasks/${id}`,
    method: 'put',
    data
  });
};

/**
 * 删除单个任务
 */
export const deleteTaskApi = (id, cascade = false) => {
  return request({
    url: `/tasks/${id}`,
    method: 'delete',
    data: { cascade }
  });
};

// 获取精简数据
export const getPanoramaTasksApi = () => {
  return request({
    url: '/tasks',
    method: 'get',
    params: { view: 'compact' }
  });
};

// 获取单个详情
export const getTaskDetailApi = (id) => {
  return request({
    url: `/tasks/${id}`,
    method: 'get'
  });
};


export const getTaskStatsApi = () => {
  return request({
    url: '/tasks/stats',
    method: 'get'
  });
};

// 新增依赖管理 API
export const getTaskDependenciesApi = (taskId) => {
  return request({
    url: `/tasks/${taskId}/dependencies`,
    method: 'get'
  });
};

export const addTaskDependencyApi = (taskId, dependsOnId) => {
  return request({
    url: `/tasks/${taskId}/dependencies/${dependsOnId}`,
    method: 'post'
  });
};

export const removeTaskDependencyApi = (taskId, dependsOnId) => {
  return request({
    url: `/tasks/${taskId}/dependencies/${dependsOnId}`,
    method: 'delete'
  });
};

export const checkCircularDependencyApi = (taskId, dependsOnId) => {
  return request({
    url: '/tasks/dependencies/circular-check',
    method: 'post',
    data: { task_id: taskId, depends_on_id: dependsOnId }
  });
};

export const getTaskLogsApi = (taskId) => {
  return request({
    url: `/tasks/${taskId}/logs`,
    method: 'get'
  });
};