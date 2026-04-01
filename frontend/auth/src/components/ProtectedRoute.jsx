import React from 'react';
import { Navigate } from 'react-router-dom';

/**
 * 路由守卫组件
 * 设计意图：拦截未登录用户，保护 /tasks 等敏感路径
 */
const ProtectedRoute = ({ children }) => {
    // 从本地存储检查 Token 是否存在
    const token = localStorage.getItem('token');

    if (!token) {
        // 未登录则强制重定向至登录页
        return <Navigate to="/login" replace />;
    }

    // 已登录则渲染子组件
    return children;
};

export default ProtectedRoute;