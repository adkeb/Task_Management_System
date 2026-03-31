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

    // 监听 shakeField，动画结束后重置，以便下次触发
    React.useEffect(() => {
        if (shakeField) {
            const timer = setTimeout(() => setShakeField(''), 400); // 动画时长400ms
            return () => clearTimeout(timer);
        }
    }, [shakeField]);
    // TODO: 逻辑函数

    return (
        <div className="space-y-4">
            {/* 用户名输入组 */}
            <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">用户名</label>
                <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    // 根据正则结果展现边框颜色，并在不合法时触发震动动画
                    className={`w-full px-4 py-2 border rounded-md outline-none transition-all
        ${shakeField === 'username' ? 'animate-shake' : ''}
        ${username && (USERNAME_REGEX.test(username) ? 'border-green-500' : 'border-red-500')}
      `}
                    placeholder="4-20位字母/数字/下划线"
                />
                {/* 实时提示文本 */}
                {username && !USERNAME_REGEX.test(username) && (
                    <p className="text-xs text-red-500 mt-1">格式不正确：需4-20位字母/数字/下划线</p>
                )}
            </div>

            {/* TODO: 密码框 */}
        </div>
    );
};

export default Register;