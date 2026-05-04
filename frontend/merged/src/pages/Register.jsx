import React, { useState } from 'react';
import { USERNAME_REGEX, PASSWORD_REGEX, registerApi } from '../api/auth';
import { HTTP_STATUS } from '../api/const';
import { Eye, EyeOff } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import StatusModal from '../components/StatusModal';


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
    const [showSuccessModal, setShowSuccessModal] = useState(false);

    // 反馈状态
    const [shakeField, setShakeField] = useState('');       // 当前震动的字段 ('username' | 'password')
    const [errorMessage, setErrorMessage] = useState('');   // 错误提示文本

    const navigate = useNavigate();

    // 在组件渲染逻辑中计算
    const isFormValid = USERNAME_REGEX.test(username) &&
        PASSWORD_REGEX.test(password) &&
        isAgreed;

    // 监听 shakeField，动画结束后重置，以便下次触发
    React.useEffect(() => {
        if (shakeField) {
            const timer = setTimeout(() => setShakeField(''), 400); // 动画时长400ms
            return () => clearTimeout(timer);
        }
    }, [shakeField]);

    /**
     * 提交注册数据到后端
     * 针对后端返回的 400, 409 等错误进行分类反馈
     */
    const submitData = async () => {
        try {
            const res = await registerApi({ username, password });
            // 如果后端注册接口也返回了用户信息，说明自动登录成功
            if (res.username) {
                localStorage.setItem('user', JSON.stringify({ 
                    username: res.username,
                    user_id: res.user_id
                }));
                navigate('/tasks'); // 立即跳转到任务页
            } else {
                // 如果后端注册只给成功消息，则显示成功弹窗提示用户登录
                setShowSuccessModal(true);
            }
        } catch (err) {
            // err.data.error 对应后端 jsonify({'error': '...'}) 
            const serverError = err.data?.error || '注册失败';
            setErrorMessage(serverError);

            // 逻辑判定：如果是用户名重复(409)或用户名格式错误，震动用户名框 
            if (err.status === HTTP_STATUS.CONFLICT || serverError.includes('用户名')) {
                setShakeField('username');
            } else if (serverError.includes('密码')) {
                setShakeField('password');
            }
        }
    };

    /**
     * 优先级拦截校验流程
     * @returns {boolean} 是否通过校验
     */
    const validateFlow = () => {
        // 用户名校验（空 -> 格式）
        if (!username) {
            setShakeField('username');
            setErrorMessage('用户名不能为空'); // 空状态提示
            return false;
        }
        if (!USERNAME_REGEX.test(username)) {
            setShakeField('username');
            setErrorMessage('用户名格式错误：需4-20位字母/数字/下划线');
            return false;
        }

        // 密码校验（空 -> 格式）
        if (!password) {
            setShakeField('password');
            setErrorMessage('密码不能为空');
            return false;
        }
        if (!PASSWORD_REGEX.test(password)) {
            setShakeField('password');
            setErrorMessage('密码格式错误：需6-64位字母和数字');
            return false;
        }

        setErrorMessage(''); // 校验通过清空错误
        return true;
    };

    // 立即注册点击
    const handleRegisterClick = () => {
        if (!validateFlow()) return; // 输入校验

        if (!isAgreed) {
            setShowModal(true); // 协议校验
            return;
        }
        submitData();
    };

    const handleFormSubmit = (e) => {
        e.preventDefault(); // 阻止表单默认提交刷新行为
        handleRegisterClick();
    };

    const handleUsernameChange = (val) => {
        setUsername(val);
        // 如果当前存在关于用户名的报错，立即清空
        if (errorMessage.includes('用户名')) {
            setErrorMessage('');
        }
    };

    const handlePasswordChange = (val) => {
        setPassword(val);
        if (errorMessage.includes('密码')) {
            setErrorMessage('');
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 p-4">
            {/* 使用白色卡片 */}
            <div className="bg-white p-8 rounded-2xl shadow-xl w-full max-w-md border border-gray-100">
                <div className="text-center mb-8">
                    <h2 className="text-3xl font-bold text-gray-800">创建账号</h2>
                    <p className="text-gray-400 mt-2">加入我们，开始高效管理任务</p>
                </div>

                {/* 表单部分：绑定 handleFormSubmit */}
                <form onSubmit={handleFormSubmit} className="space-y-6">

                    {/* 用户名输入组 */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">用户名</label>
                        <input
                            type="text"
                            value={username}
                            onChange={(e) => handleUsernameChange(e.target.value)}
                            // 根据正则结果展现边框颜色，并在不合法时触发震动动画
                            className={`w-full px-4 py-2 border rounded-md outline-none transition-all
        ${shakeField === 'username' ? 'animate-shake' : ''}
        ${/* 如果有明确的错误消息（如为空或后端报错），显示红色 */
                                errorMessage.includes('用户名') ? 'border-red-500 bg-red-50' :
                                    /* 如果有输入，按正则显示红绿 */
                                    username ? (USERNAME_REGEX.test(username) ? 'border-green-500' : 'border-red-500 bg-red-50') :
                                        /* 默认状态 */
                                        'border-gray-300'
                                }
      `}
                            placeholder="4-20位字母/数字/下划线"
                        />

                        {/* 错误提示文字：支持显示实时格式错误 OR 提交后的错误消息 */}
                        {errorMessage.includes('用户名') ? (
                            <p className="text-xs text-red-500 mt-1 animate-pulse">{errorMessage}</p>
                        ) : (
                            username && !USERNAME_REGEX.test(username) && (
                                <p className="text-xs text-red-500 mt-1">需4-20位字母/数字/下划线</p>
                            )
                        )}
                    </div>

                    {/* 密码输入组 */}
                    <div className="relative">
                        <label className="block text-sm font-medium text-gray-700 mb-1">密码</label>
                        <div className="relative">
                            <input
                                type={showPassword ? "text" : "password"}
                                value={password}
                                onChange={(e) => handlePasswordChange(e.target.value)}
                                className={`w-full px-4 py-2 border rounded-md outline-none transition-all pr-10
        ${shakeField === 'password' ? 'animate-shake' : ''}
        ${errorMessage.includes('密码') ? 'border-red-500 bg-red-50' :
                                        password ? (PASSWORD_REGEX.test(password) ? 'border-green-500' : 'border-red-500 bg-red-50') :
                                            'border-gray-300'
                                    }
      `}
                                placeholder="6-64位，含字母和数字"
                            />
                            {/* 密码可见性切换按钮 */}
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 focus:outline-none flex items-center"
                            >
                                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                            </button>
                        </div>
                        {/* 提示文字 */}
                        {errorMessage.includes('密码') ? (
                            <p className="text-xs text-red-500 mt-1 animate-pulse">{errorMessage}</p>
                        ) : (
                            password && !PASSWORD_REGEX.test(password) && (
                                <p className="text-xs text-red-500 mt-1">需6-64位并包含字母与数字</p>
                            )
                        )}
                    </div>

                    {/* 协议勾选 */}
                    <div className="flex items-center space-x-2 py-2">
                        <input
                            type="checkbox"
                            id="agree"
                            checked={isAgreed}
                            onChange={(e) => setIsAgreed(e.target.checked)}
                            className="w-4 h-4 cursor-pointer"
                        />
                        <label htmlFor="agree" className="text-sm text-gray-600 cursor-pointer">
                            我已阅读并同意 <button type="button" onClick={() => setShowModal(true)} className="text-blue-500 hover:underline">服务协议</button>
                        </label>
                    </div>

                    {/* 注册按钮：伪装禁用状态 */}
                    <button
                        onClick={handleRegisterClick}
                        className={`w-full py-2 rounded-md font-bold transition-all duration-300 mt-4 
    ${isFormValid
                                ? 'bg-blue-600 text-white hover:bg-blue-700 shadow-lg'
                                : 'bg-gray-200 text-gray-400 cursor-not-allowed'}`}
                    >
                        立即注册
                    </button>
                </form>
                <p className="text-center text-sm text-gray-500 mt-4">
                    已有账号？{' '}
                    <button
                        type="button" // 显式声明 type 防止触发表单提交
                        onClick={() => navigate('/login')}
                        className="text-blue-500 hover:underline font-medium transition-colors"
                    >
                        立即登录
                    </button>
                </p>

                {showModal && (
                    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                        <div className="bg-white p-6 rounded-xl max-w-sm w-full shadow-2xl transform transition-all">
                            <h3 className="text-xl font-bold mb-4 text-gray-800 border-b pb-2">用户服务协议</h3>

                            <div className="text-sm text-gray-600 h-48 overflow-y-auto mb-6 p-3 bg-gray-50 rounded border border-gray-100 leading-relaxed">
                                <p className="mb-2 font-semibold">欢迎使用协作任务管理系统：</p>
                                <p>1. 本系统仅供软件工程课程 Lab1 实验使用 。</p>
                                <p>2. 请勿上传真实敏感信息，数据库将定期清理 。</p>
                                <p>3. 注册即视为同意本校学术诚信守则，严禁代码抄袭 。</p>
                                <p className="mt-4 text-xs text-gray-400">更新日期：2026年3月</p>
                            </div>

                            <div className="flex space-x-3">
                                {/* 取消按钮：仅关闭弹窗，不修改勾选状态 */}
                                <button
                                    type="button"
                                    onClick={() => setShowModal(false)}
                                    className="flex-1 px-4 py-2 border border-gray-300 text-gray-600 rounded-lg hover:bg-gray-50 transition-colors font-medium"
                                >
                                    取消
                                </button>

                                {/* 同意按钮：先校验再提交，确保即使通过弹窗进入也能拦截非法输入 */}
                                <button
                                    type="button"
                                    onClick={() => {
                                        if (validateFlow()) {
                                            setIsAgreed(true);
                                            setShowModal(false);
                                            submitData();
                                        } else {
                                            // 如果校验失败，关闭弹窗以便用户看到震动和错误提示
                                            setShowModal(false);
                                        }
                                    }}
                                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 shadow-md shadow-blue-200 transition-all font-medium"
                                >
                                    同意并注册
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* 注册成功提示弹窗 */}
                <StatusModal
                    isOpen={showSuccessModal}
                    onClose={() => navigate('/login')} // 点击背景或关闭时跳转
                    onConfirm={() => navigate('/login')} // 点击按钮时跳转
                    title="注册成功！"
                    content="您的账号已准备就绪，现在就去开启高效的一天吧。"
                    type="success"
                    buttonText="去登录"
                />

            </div>
        </div>
    );
};

export default Register;