import axios from 'axios';
import { HTTP_STATUS } from './const';

/**
 * 创建 Axios 实例
 */
const service = axios.create({
    baseURL: '/api',
    timeout: 5000
});

/**
 * 请求拦截器：自动注入 Token，从本地存储读取身份证明
 */
service.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('token');
        if (token) {
            config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

/**
 * 响应拦截器：精细化错误反馈
 */
service.interceptors.response.use(
    (response) => {
        // 后端成功时返回 200 
        return response.data;
    },
    (error) => {
        // 获取错误状态码 
        const status = error.response?.status;
        const message = error.response?.data?.message || error.response?.data?.error || '网络繁忙，请稍后再试';

        // 如果收到 401 错误，说明登录失效 
        if (status === HTTP_STATUS.UNAUTHORIZED) {
            console.warn("登录已失效，正在清理凭证...");
            // 清除本地存储中的 token 和用户信息 
            localStorage.removeItem('token');
            localStorage.removeItem('user');
        }

        return Promise.reject({
            message,
            status: status,
            data: error.response?.data
        });
    }
);

export default service;