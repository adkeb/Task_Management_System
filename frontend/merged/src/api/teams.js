import request from './request';

/**
 * 获取当前用户所在的所有团队
 * @returns {Promise}
 */
export function getMyTeams() {
  return request.get('/teams');
}

/**
 * 创建新团队
 * @param {Object} data - 团队数据，例如: { name: '团队名称', description: '团队描述' }
 * @returns {Promise}
 */
export function createTeam(data) {
  return request.post('/teams', data);
}

/**
 * 获取团队详情
 * @param {number|string} teamId 
 * @returns {Promise}
 */
export function getTeamDetail(teamId) {
  return request.get(`/teams/${teamId}`);
}

/**
 * 向团队中添加成员 (Owner 权限)
 * @param {number|string} teamId 
 * @param {Object} data - 成员数据，例如 { userId: 123 } 或 { username: 'xxx' }
 * @returns {Promise}
 */
export function addTeamMember(teamId, data) {
  return request.post(`/teams/${teamId}/members`, data);
}

/**
 * 修改团队成员角色 (Owner 权限，可设置 Member/Admin)
 * @param {number|string} teamId 
 * @param {number|string} userId - 被修改角色的用户ID
 * @param {Object} data - 新角色数据，例如 { role: 'Admin' }
 * @returns {Promise}
 */
export function updateMemberRole(teamId, userId, data) {
  return request.put(`/teams/${teamId}/members/${userId}/role`, data);
}

/**
 * 获取团队的任务列表
 * @param {number|string} teamId 
 * @param {Object} params - 查询参数，例如 { page, size, tag_id, sort_by, order }
 * @returns {Promise}
 */
export function getTeamTasks(teamId, params = {}) {
  return request.get(`/teams/${teamId}/tasks`, { params });
}

/**
 * 获取团队任务可用标签
 * @param {number|string} teamId
 * @returns {Promise}
 */
export function getTeamTaskTags(teamId) {
  return request.get(`/teams/${teamId}/tags`);
}

/**
 * 为团队创建新标签 (Owner/Admin 权限)
 * @param {number|string} teamId 
 * @param {Object} data - { name, color }
 * @returns {Promise}
 */
export function createTeamTagApi(teamId, data) {
    return request.post(`/teams/${teamId}/tags`, data);
}

/**
 * 删除团队标签 (Owner/Admin 权限)
 * @param {number|string} teamId 
 * @param {number|string} tagId 
 * @returns {Promise}
 */
export function deleteTeamTagApi(teamId, tagId) {
    return request.delete(`/teams/${teamId}/tags/${tagId}`);
}

/**
 * 获取分配给当前用户的团队任务
 * @param {Object} params - 查询参数，例如 { sort_by, order }
 * @returns {Promise}
 */
export function getAssignedTeamTasksApi(params = {}) {
  return request.get('/teams/tasks/assigned', {
    params: {
      assigned_to: 'me',
      ...params
    }
  });
}

/**
 * 在团队中创建任务 (Owner/Admin 权限)
 * @param {number|string} teamId 
 * @param {Object} taskData - 任务详情
 * @returns {Promise}
 */
export function createTeamTask(teamId, taskData) {
  return request.post(`/teams/${teamId}/tasks`, taskData);
}

/**
 * 更新团队任务 (Owner/Admin 权限)
 * @param {number|string} teamId 
 * @param {number|string} taskId 
 * @param {Object} taskData 
 * @returns {Promise}
 */
export function updateTeamTask(teamId, taskId, taskData, params = {}) {
  return request.put(`/teams/${teamId}/tasks/${taskId}`, taskData, { params });
}

/**
 * 删除团队任务 (Owner/Admin 权限)
 * @param {number|string} teamId
 * @param {number|string} taskId
 * @returns {Promise}
 */
export function deleteTeamTask(teamCode, taskId, cascade = false) {
  return request.delete(`/teams/${teamCode}/tasks/${taskId}`, { data: { cascade } });
}

/**
 * 删除团队 (Owner 权限)
 * @param {number|string} teamId
 * @returns {Promise}
 */
export function deleteTeam(teamId) {
  return request.delete(`/teams/${teamId}`);
}

/**
 * 退出团队
 * @param {number|string} teamId
 * @returns {Promise}
 */
export function leaveTeam(teamCode) {
  return request.post(`/teams/${teamCode}/leave`);
}

/**
 * 移除团队成员 (Owner 权限)
 * @param {number|string} teamId
 * @param {number|string} userId
 * @returns {Promise}
 */
export function removeTeamMember(teamCode, userId) {
  return request.delete(`/teams/${teamCode}/members/${userId}`);
}

/**
 * 转让团队所有权 (Owner 权限)
 * @param {number|string} teamId
 * @param {Object} data - 例如 { userId: 123 }
 * @returns {Promise}
 */
export function transferOwnership(teamId, data) {
  return request.put(`/teams/${teamId}/transfer`, data);
}

// 新增 Owner 离开接口
export function ownerLeaveWithTransfer(teamCode, successorId = null) {
  const data = successorId ? { successor_id: successorId } : {};
  return request.post(`/teams/${teamCode}/leave-with-transfer`, data);
}

// 新增解散团队接口
export function dissolveTeam(teamCode) {
  return request.delete(`/teams/${teamCode}/dissolve`);
}

// 新增副 Owner 管理接口
export function setDeputyOwner(teamCode, deputyOwnerId) {
  return request.put(`/teams/${teamCode}/deputy-owner`, { deputy_owner_id: deputyOwnerId });
}

export function getDeputyOwner(teamCode) {
  return request.get(`/teams/${teamCode}/deputy-owner`);
}

export function removeDeputyOwner(teamCode) {
  return request.delete(`/teams/${teamCode}/deputy-owner`);
}

// 新增团队任务依赖管理接口
export function getTeamTaskDependencies(teamCode, taskId) {
  return request.get(`/teams/${teamCode}/tasks/${taskId}/dependencies`);
}

export function addTeamTaskDependency(teamCode, taskId, dependsOnId) {
  return request.post(`/teams/${teamCode}/tasks/${taskId}/dependencies/${dependsOnId}`);
}

export function removeTeamTaskDependency(teamCode, taskId, dependsOnId) {
  return request.delete(`/teams/${teamCode}/tasks/${taskId}/dependencies/${dependsOnId}`);
}

export function checkTeamTaskCircularDependency(teamCode, taskId, dependsOnId) {
  return request.post(`/teams/${teamCode}/tasks/dependencies/circular-check`, {
    task_id: taskId,
    depends_on_id: dependsOnId
  });
}

export function getTeamTaskLogsApi(teamCode, taskId) {
  return request.get(`/teams/${teamCode}/tasks/${taskId}/logs`);
}