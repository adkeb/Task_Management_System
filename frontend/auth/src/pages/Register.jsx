import React, { useState } from 'react';
import { USERNAME_REGEX, PASSWORD_REGEX, registerApi } from '../api/auth';

/**
 * 注册页面组件
 * 实现实时校验、震动反馈及协议自动关联逻辑
 */
const Register = () => {
    // 基础输入状态
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');

    // UI 交互状态
    const [showPassword, setShowPassword] = useState(false); // 密码可见性
    const [isAgreed, setIsAgreed] = useState(false);         // 协议勾选
    const [showModal, setShowModal] = useState(false);       // 协议弹窗控制

    // 反馈状态
    const [shakeField, setShakeField] = useState('');       // 当前震动的字段 ('username' | 'password')
    const [errorMessage, setErrorMessage] = useState('');   // 错误提示文本

    // TODO: 逻辑函数

    return (
        <div className="min-h-screen bg-gray-100 flex items-center justify-center p-4">
            <div className="bg-white p-8 rounded-lg shadow-md w-full max-w-md">
                <h2 className="text-2xl font-bold mb-6 text-center text-gray-800">创建账号</h2>
                {/* TODO: 具体的表单内容*/}
            </div>
        </div>
    );
};

export default Register;