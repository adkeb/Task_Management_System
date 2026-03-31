import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, EyeOff } from 'lucide-react';
import { loginApi } from '../api/auth';
import { HTTP_STATUS } from '../api/const';

/**
 * 登录页面组件
 * 实现模糊错误提示与 Token 持久化
 */
const Login = () => {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [shakeField, setShakeField] = useState('');
    const [errorMessage, setErrorMessage] = useState('');
    const navigate = useNavigate();

    // TODO: 处理逻辑

    return (
        <div className="min-h-screen bg-gray-100 flex items-center justify-center p-4">
            <div className="bg-white p-8 rounded-xl shadow-md w-full max-w-md">
                <h2 className="text-2xl font-bold mb-6 text-center text-gray-800">欢迎回来</h2>
                <div className="space-y-4">
                    {/* 用户名与密码输入框结构复用注册页的样式 */}
                </div>
            </div>
        </div>
    );
};

export default Login;