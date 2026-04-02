import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Loader2 } from 'lucide-react'; // 引入 Loader 图标
import { loginApi } from '../api/auth';
import { AUTH_CONFIG, HTTP_STATUS } from '../api/const';

/**
 * 登录页面组件
 * 核心逻辑：模糊化错误提示、请求防抖、Token 持久化
 */
const Login = () => {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [loading, setLoading] = useState(false); // 防止重复点击
    const [shakeField, setShakeField] = useState('');
    const [errorMessage, setErrorMessage] = useState('');
    const navigate = useNavigate();

    // 动画重置逻辑
    useEffect(() => {
        if (shakeField) {
            const timer = setTimeout(() => setShakeField(''), 400);
            return () => clearTimeout(timer);
        }
    }, [shakeField]);

    /**
     * 执行登录提交
     */
    const handleLogin = async () => {
        // 基础非空校验
        if (!username) {
            setShakeField('username');
            setErrorMessage('请输入用户名');
            return;
        }
        if (!password) {
            setShakeField('password');
            setErrorMessage('请输入密码');
            return;
        }

        setLoading(true);
        setErrorMessage('');

        try {
            const res = await loginApi({ username, password });

            // 登录成功后存储 Token 和用户信息
            localStorage.setItem('token', res.access_token || res.token);
            localStorage.setItem('user', JSON.stringify(res.user || { username }));

            // 跳转到任务列表
            // navigate('/tasks');
            // 登录成功后
            navigate('/tasks');  // 替代原来的 window.location.href
        } catch (err) {
            const backendMessage = err.data?.error || '服务器连接失败，请稍后再试';
            setErrorMessage(backendMessage);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-100 flex items-center justify-center p-4">
            <div className="bg-white p-8 rounded-xl shadow-md w-full max-w-md">
                <h2 className="text-2xl font-bold mb-6 text-center text-gray-800">欢迎回来</h2>

                <div className="space-y-4">
                    {/* 用户名 */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">用户名</label>
                        <input
                            type="text"
                            value={username}
                            onChange={(e) => { setUsername(e.target.value); setErrorMessage(''); }}
                            maxLength={AUTH_CONFIG.USER_MAX}
                            className={`w-full px-4 py-2 border rounded-md outline-none transition-all
                ${shakeField === 'username' ? 'animate-shake border-red-500' : 'border-gray-300 focus:border-blue-500'}
              `}
                        />
                    </div>

                    {/* 密码 */}
                    <div className="relative">
                        <label className="block text-sm font-medium text-gray-700 mb-1">密码</label>
                        <div className="relative">
                            <input
                                type={showPassword ? "text" : "password"}
                                value={password}
                                onChange={(e) => { setPassword(e.target.value); setErrorMessage(''); }}
                                maxLength={AUTH_CONFIG.PWD_MAX}
                                className={`w-full px-4 py-2 border rounded-md outline-none transition-all pr-10
                  ${shakeField === 'password' ? 'animate-shake border-red-500' : 'border-gray-300 focus:border-blue-500'}
                `}
                            />
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400"
                            >
                                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                            </button>
                        </div>
                    </div>

                    {/* 模糊错误提示 */}
                    {errorMessage && (
                        <p className="text-xs text-red-500 text-center animate-pulse">{errorMessage}</p>
                    )}

                    <button
                        onClick={handleLogin}
                        disabled={loading}
                        className={`w-full py-2 rounded-md font-bold text-white transition-all flex items-center justify-center
              ${loading ? 'bg-blue-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}
            `}
                    >
                        {loading ? <Loader2 className="animate-spin mr-2" size={18} /> : '登录'}
                    </button>

                    <p className="text-center text-sm text-gray-500 mt-4">
                        还没有账号？ <button onClick={() => navigate('/register')} className="text-blue-500 hover:underline">立即注册</button>
                    </p>
                </div>
            </div>
        </div>
    );
};

export default Login;