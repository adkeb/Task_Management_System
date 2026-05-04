import React from 'react';
import { Navigate } from 'react-router-dom';

/**
 * 路由守卫组件
 * 设计意图：拦截未登录用户，保护 /tasks 等敏感路径
 */
const ProtectedRoute = ({ children }) => {
    // 检查用户信息是否存在 (现在 token 存储在 HttpOnly Cookie 中，JS 无法读取)
    // 实际更可靠的方法是在 App 入口或这里调用一次 /me 接口，但为了性能通常先看 localStorage 是否有基本信息
    const user = localStorage.getItem('user');

    if (!user) {
        // 未登录则强制重定向至登录页
        return <Navigate to="/login" replace />;
    }

    // 已登录则渲染子组件
    return children;
};

export default ProtectedRoute;