import request from './request';

// 用户名正则：4-20位字母/数字/下划线 
export const USERNAME_REGEX = /^[a-zA-Z0-9_]{4,20}$/;

// 密码正则：6-64个字符，且必须包含字母和数字 
export const PASSWORD_REGEX = /^(?=.*[a-zA-Z])(?=.*\d).{6,64}$/;

/**
 * 用户登录
 * @param {Object} data - 登录信息 {username, password}
 */
export const loginApi = (data) => {
    return request({
        url: '/auth/login',
        method: 'post',
        data
    });
};

/**
 * 用户注册
 * @param {Object} data - 注册信息 {username, password}
 */
export const registerApi = (data) => {
    return request({
        url: '/auth/register',
        method: 'post',
        data
    });
};

/**
 * 用户退出登录
 */
export const logoutApi = () => {
    return request({
        url: '/auth/logout',
        method: 'post'
    });
};

/**
 * 获取当前登录用户信息
 */
export const fetchMeApi = () => {
    return request({
        url: '/auth/me',
        method: 'get'
    });
};