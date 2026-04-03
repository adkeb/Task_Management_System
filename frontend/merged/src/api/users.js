import request from './request';

/**
 * 获取用户完整个人资料
 * 返回数据包含：username, nickname, avatar_url, bio, tags 等
 */
export const getUserProfileApi = () => {
    return request({
        url: '/users/profile',
        method: 'get'
    });
};

/**
 * 更新用户基础信息
 * @param {Object} data - 包含 nickname, bio, avatar_url (均为可选)
 */
export const updateProfileApi = (data) => {
    return request({
        url: '/users/profile',
        method: 'put',
        data: data
    });
};

/**
 * 修改密码
 * @param {Object} data - 包含 old_password, new_password, confirm_password
 */
export const changePasswordApi = (data) => {
    return request({
        url: '/users/change-password',
        method: 'post',
        data: data
    });
};