import axios from 'axios';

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
        // 将后端的错误 message 提取出来，供 UI 层的震动气泡使用
        const message = error.response?.data?.message || '网络繁忙，请稍后再试';
        return Promise.reject({
            message,
            status: error.response?.status,
            data: error.response?.data
        });
    }
);

export default service;