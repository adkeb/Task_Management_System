import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Camera, ShieldCheck, Tag, LogOut, Edit3 } from 'lucide-react';
import { getUserProfileApi, updateProfileApi, changePasswordApi } from '../api/users';
import { logoutApi } from '../api/auth';
import { TaskTag } from '../components/TaskTags';
import { getTagsApi, createTagApi, deleteTagApi, updateTagApi } from '../api/tags';
import { TAG_CONFIG } from '../constants/index';

const ProfilePage = () => {
    const navigate = useNavigate();
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const [isEditing, setIsEditing] = useState(false);
    const [editData, setEditData] = useState({
        nickname: '',
        bio: '',
        avatar_url: ''
    });

    const fileInputRef = useRef(null);
    const [isPasswordModalOpen, setIsPasswordModalOpen] = useState(false);
    const [pwdData, setPwdData] = useState({
        old_password: '',
        new_password: '',
        confirm_password: ''
    });
    const [userTags, setUserTags] = useState([]);
    const [isAdding, setIsAdding] = useState(false);
    const [newTag, setNewTag] = useState({ name: '', color: TAG_CONFIG.DEFAULT_NEW_COLOR });
    const [editingTagId, setEditingTagId] = useState(null); // 记录正在编辑的标签 ID
    const [editTagData, setEditTagData] = useState({ name: '', color: '' });

    // 重置并关闭模态框
    const closePwdModal = () => {
        setIsPasswordModalOpen(false);
        setPwdData({ old_password: '', new_password: '', confirm_password: '' });
    };

    // 初始化获取数据
    useEffect(() => {
        fetchUserProfile();
        fetchUserTags();
    }, []);

    const fetchUserProfile = async () => {
        try {
            const res = await getUserProfileApi();
            setUser(res);
        } catch (err) {
            console.error("获取资料失败", err);
        } finally {
            setLoading(false);
        }
    };

    const fetchUserTags = async () => {
        try {
            const res = await getTagsApi();
            setUserTags(res);
        } catch (err) {
            console.error("加载标签失败", err);
        }
    };

    const handleLogout = async () => {
        try {
            await logoutApi();
        } catch (err) {
            console.error("Logout failed:", err);
        }
        localStorage.removeItem('user'); // 清理用户信息
        navigate('/login');
    };

    if (loading) return <div className="h-screen flex items-center justify-center bg-gray-50">加载中...</div>;

    const handleAvatarClick = () => {
        if (isEditing) {
            fileInputRef.current.click(); // 触发文件选择器
        }
    };

    // 进入编辑模式时，同步当前用户信息
    const startEditing = () => {
        setEditData({
            nickname: user?.nickname || '',
            bio: user?.bio || '',
            avatar_url: user?.avatar_url || ''
        });
        setIsEditing(true);
    };

    // 提交修改
    const handleUpdateProfile = async () => {
        try {
            const res = await updateProfileApi(editData);
            setUser(res.user); // 更新本地显示的资料
            setIsEditing(false);

        } catch (err) {
            alert(err.response?.data?.error || "更新失败");
        }
    };

    const handlePasswordChange = async () => {
        // 前端初步校验
        if (!pwdData.old_password || !pwdData.new_password || !pwdData.confirm_password) {
            alert("请填写完整密码信息");
            return;
        }
        if (pwdData.new_password !== pwdData.confirm_password) {
            alert("两次输入的新密码不一致！");
            return;
        }
        if (pwdData.new_password.length < 6) {
            alert("新密码长度不能少于 6 位");
            return;
        }

        try {
            const res = await changePasswordApi(pwdData);
            alert(res.message || "密码修改成功，请重新登录");

            // 密码修改后通常需要强制重新登录以更新 Token
            handleLogout();
        } catch (err) {
            // 后端会返回“旧密码错误”等提示
            const errorMsg = err.response?.data?.error || err.message || "修改失败";
            console.error("捕获到错误:", errorMsg);
            alert(errorMsg);
        }
    };

    const handleFileChange = (e) => {
        const file = e.target.files[0];
        if (!file) return;

        // 限制文件后缀名和大小
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif'];
        if (!allowedTypes.includes(file.type)) {
            alert("仅支持 JPG, PNG, GIF 格式的图片");
            return;
        }
        if (file.size > 2 * 1024 * 1024) { // 限制 2MB
            alert("图片大小不能超过 2MB");
            return;
        }

        // 将图片转为 Base64 字符串
        const reader = new FileReader();
        reader.onloadend = () => {
            setEditData({ ...editData, avatar_url: reader.result });
        };
        reader.readAsDataURL(file);
    };

    // 提交新增
    const handleAddTag = async () => {
        const trimmedName = newTag.name.trim();
        if (!trimmedName) {
            alert("标签名称不能为空");
            return;
        }
        try {
            const res = await createTagApi({
                name: trimmedName,
                color: newTag.color
            });

            // 更新本地列表并重置状态
            setUserTags([...userTags, res]);
            setNewTag({ name: '', color: '#3b82f6' });
            setIsAdding(false);
        } catch (err) {
            // 捕获同名冲突或达到上限的错误
            alert(err.response?.data?.error || err.message || "添加失败");
        }
    };
    const handleDeleteTag = async (id) => {
        if (!window.confirm("确定删除该标签吗？相关任务将变为无标签状态。")) return;
        try {
            await deleteTagApi(id);
            setUserTags(userTags.filter(t => t.id !== id));
        } catch (err) {
            alert(err.response?.data?.error || err.message || "删除失败");
        }
    };

    // 进入标签编辑模式
    const startEditingTag = (tag) => {
        setEditingTagId(tag.id);
        setEditTagData({ name: tag.name, color: tag.color });
    };

    // 提交修改
    const handleUpdateTag = async (id) => {
        if (!editTagData.name.trim()) return alert("名称不能为空");
        try {
            const res = await updateTagApi(id, editTagData);
            // 更新本地数组
            setUserTags(userTags.map(t => t.id === id ? res : t));
            setEditingTagId(null);
        } catch (err) {
            alert(err.response?.data?.error || err.message || "修改失败");
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 p-4 md:p-8">
            {/* 顶部导航 */}
            <div className="max-w-5xl mx-auto mb-8 flex items-center justify-between">
                <button
                    onClick={() => navigate('/tasks')}
                    className="flex items-center text-gray-500 hover:text-gray-800 transition-colors"
                >
                    <ArrowLeft size={20} className="mr-2" />
                    <span className="font-bold">返回任务管理</span>
                </button>
                <button
                    onClick={handleLogout}
                    className="flex items-center text-red-500 hover:text-red-700 font-bold text-sm"
                >
                    <LogOut size={18} className="mr-2" />
                    退出登录
                </button>
            </div>

            <div className="max-w-5xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* 左侧：个人基本信息卡片 */}
                <div className="lg:col-span-1 space-y-6">
                    <div className="bg-white rounded-3xl p-8 shadow-sm border border-gray-100 text-center relative overflow-hidden">
                        {/* 头像区域 */}
                        <div className="relative inline-block mb-4 group cursor-pointer" onClick={handleAvatarClick}>
                            <img
                                src={isEditing ? editData.avatar_url : (user?.avatar_url || '/default-avatar.jpg')}
                                alt="Avatar"
                                className="w-32 h-32 rounded-full object-cover border-4 border-gray-50 shadow-inner group-hover:opacity-80 transition-opacity"
                            />
                            {isEditing && (
                                <div className="absolute inset-0 bg-black/20 rounded-full flex items-center justify-center">
                                    <Camera size={24} className="text-white opacity-70" />
                                </div>
                            )}
                            {/* 隐藏的文件输入框 */}
                            <input
                                type="file"
                                ref={fileInputRef}
                                onChange={handleFileChange}
                                accept=".jpg,.jpeg,.png,.gif"
                                className="hidden"
                            />
                        </div>

                        {isEditing ? (
                            /* 编辑模式表单 */
                            <div className="space-y-4 text-left">
                                <div>
                                    <label className="text-[10px] font-bold text-gray-400 uppercase">昵称 (20字以内)</label>
                                    <input
                                        type="text"
                                        value={editData.nickname}
                                        onChange={(e) => setEditData({ ...editData, nickname: e.target.value })}
                                        className="w-full mt-1 px-3 py-2 bg-gray-50 border border-gray-100 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                                <div>
                                    <label className="text-[10px] font-bold text-gray-400 uppercase">个人简介 (200字以内)</label>
                                    <textarea
                                        value={editData.bio}
                                        onChange={(e) => setEditData({ ...editData, bio: e.target.value })}
                                        className="w-full mt-1 px-3 py-2 bg-gray-50 border border-gray-100 rounded-xl text-sm h-24 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                                <div className="flex gap-2 pt-2">
                                    <button onClick={handleUpdateProfile} className="flex-1 py-2 bg-blue-600 text-white rounded-xl font-bold text-sm shadow-md shadow-blue-100">保存</button>
                                    <button onClick={() => setIsEditing(false)} className="flex-1 py-2 bg-gray-100 text-gray-500 rounded-xl font-bold text-sm">取消</button>
                                </div>
                            </div>
                        ) : (
                            /* 浏览模式 */
                            <>
                                <h2 className="text-2xl font-bold text-gray-800">{user?.nickname || user?.username}</h2>
                                <p className="text-gray-400 text-sm mt-2 px-4 leading-relaxed whitespace-pre-wrap">
                                    {user?.bio || "这个用户很懒，什么都没有写..."}
                                </p>
                                <button
                                    onClick={startEditing}
                                    className="mt-6 w-full py-3 bg-gray-50 text-gray-600 rounded-xl font-bold text-sm hover:bg-gray-100 transition-colors flex items-center justify-center"
                                >
                                    <Edit3 size={16} className="mr-2" /> 编辑资料
                                </button>
                            </>
                        )}
                    </div>
                </div>

                {/* 右侧：账号详情与标签管理 */}
                <div className="lg:col-span-2 space-y-6">
                    {/* 登录信息 */}
                    <div className="bg-white rounded-3xl p-8 shadow-sm border border-gray-100">
                        <div className="flex items-center mb-6 text-gray-800">
                            <ShieldCheck className="mr-3 text-blue-600" size={24} />
                            <h3 className="text-lg font-bold">账号安全</h3>
                        </div>
                        <div className="space-y-4">
                            <div className="flex justify-between items-center py-3 border-b border-gray-50">
                                <span className="text-gray-500 text-sm">用户名</span>
                                <span className="font-mono font-medium">{user?.username}</span>
                            </div>
                            <div className="flex justify-between items-center py-3 border-b border-gray-50">
                                <span className="text-gray-500 text-sm">登录密码</span>
                                <span className="font-mono text-gray-400">********</span>
                                <button
                                    onClick={() => setIsPasswordModalOpen(true)}
                                    className="text-blue-600 font-bold text-sm hover:underline"
                                >
                                    修改密码
                                </button>
                            </div>
                        </div>
                    </div>

                    {/* 标签管理区域 */}
                    <div className="bg-white rounded-3xl p-8 shadow-sm border border-gray-100">
                        <div className="flex items-center justify-between mb-6">
                            <div className="flex items-center text-gray-800">
                                <Tag className="mr-3 text-indigo-600" size={24} />
                                <h3 className="text-lg font-bold">我的标签集</h3>
                            </div>
                            {/* 显示当前标签数量进度 */}
                            <span className={`text-xs font-mono font-bold px-2 py-1 rounded-lg transition-colors ${userTags.length >= TAG_CONFIG.MAX_COUNT
                                ? 'bg-red-50 text-red-500'
                                : 'bg-gray-100 text-gray-500'
                                }`}>
                                {userTags.length} / {TAG_CONFIG.MAX_COUNT}
                            </span>
                        </div>

                        {/* 标签列表 */}
                        <div className="flex flex-wrap gap-4 items-center">
                            {userTags.map(tag => (
                                <div key={tag.id}>
                                    {editingTagId === tag.id ? (
                                        <div className="flex items-center gap-2 bg-gray-50 p-1 pr-3 rounded-full border border-indigo-200 animate-in zoom-in-95">
                                            <input
                                                type="color"
                                                value={editTagData.color}
                                                onChange={(e) => setEditTagData({ ...editTagData, color: e.target.value })}
                                                className="w-6 h-6 rounded-full border-none cursor-pointer bg-transparent"
                                            />
                                            <input
                                                autoFocus
                                                type="text"
                                                value={editTagData.name}
                                                onChange={(e) => setEditTagData({ ...editTagData, name: e.target.value })}
                                                onKeyDown={(e) => e.key === 'Enter' && handleUpdateTag(tag.id)}
                                                className="bg-transparent border-none outline-none text-xs text-gray-700 w-24"
                                            />
                                            <button onClick={() => handleUpdateTag(tag.id)} className="text-indigo-600 font-bold text-xs">保存</button>
                                            <button onClick={() => setEditingTagId(null)} className="text-gray-400 font-bold text-xs">取消</button>
                                        </div>
                                    ) : (
                                        /* 普通显示模式 */
                                        <div className="group relative">
                                            <div onClick={() => startEditingTag(tag)} className="cursor-pointer hover:opacity-80 transition-opacity">
                                                <TaskTag tag={tag} isSelected={false} />
                                            </div>
                                            <button
                                                onClick={(e) => { e.stopPropagation(); handleDeleteTag(tag.id); }}
                                                className="absolute -top-1.5 -right-1.5 w-4 h-4 bg-red-500 text-white rounded-full text-[10px] opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center"
                                            >
                                                ×
                                            </button>
                                        </div>
                                    )}
                                </div>
                            ))}


                            {isAdding ? (
                                <div className="flex items-center gap-2 bg-gray-50 p-1 pr-3 rounded-full border border-blue-200 animate-in fade-in zoom-in-95 duration-200">
                                    {/* 颜色选择器：小圆点样式 */}
                                    <input
                                        type="color"
                                        value={newTag.color}
                                        onChange={(e) => setNewTag({ ...newTag, color: e.target.value })}
                                        className="w-6 h-6 rounded-full border-none cursor-pointer bg-transparent"
                                    />
                                    {/* 名称输入 */}
                                    <input
                                        autoFocus
                                        type="text"
                                        placeholder="标签名..."
                                        value={newTag.name}
                                        onChange={(e) => setNewTag({ ...newTag, name: e.target.value })}
                                        onKeyDown={(e) => e.key === 'Enter' && handleAddTag()}
                                        className="bg-transparent border-none outline-none text-xs text-gray-700 w-20"
                                    />
                                    {/* 操作按钮 */}
                                    <button onClick={handleAddTag} className="text-blue-600 font-bold text-xs hover:text-blue-800">确认</button>
                                    <button onClick={() => setIsAdding(false)} className="text-gray-400 font-bold text-xs hover:text-gray-600">取消</button>
                                </div>
                            ) : (
                                /* 只有未达到上限才显示新增按钮 */
                                userTags.length < TAG_CONFIG.MAX_COUNT && (
                                    <button
                                        onClick={() => setIsAdding(true)}
                                        className="px-4 py-1.5 border-2 border-dashed border-gray-200 rounded-full text-gray-400 text-xs font-bold hover:border-blue-400 hover:text-blue-400 hover:bg-blue-50 transition-all"
                                    >
                                        + 新增标签
                                    </button>
                                )
                            )}
                        </div>
                        {/* 提示信息 */}
                        <p className="mt-6 text-[10px] text-gray-400 uppercase tracking-widest font-medium">
                            提示：标签删除后，关联的任务将变为“无标签”状态
                        </p>
                    </div>
                </div>
            </div>

            {/* 修改密码模态框 */}
            {isPasswordModalOpen && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-in fade-in duration-200">
                    <div className="bg-white rounded-3xl p-8 w-full max-w-md shadow-2xl scale-in-center">
                        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
                            <ShieldCheck className="mr-2 text-blue-600" size={24} />
                            安全性设置：修改密码
                        </h3>

                        <div className="space-y-4">
                            <div>
                                <label className="text-xs font-bold text-gray-400 uppercase">旧密码</label>
                                <input
                                    type="password"
                                    value={pwdData.old_password}
                                    onChange={(e) => setPwdData({ ...pwdData, old_password: e.target.value })}
                                    className="w-full mt-1 px-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none"
                                />
                            </div>
                            <div>
                                <label className="text-xs font-bold text-gray-400 uppercase">新密码</label>
                                <input
                                    type="password"
                                    value={pwdData.new_password}
                                    onChange={(e) => setPwdData({ ...pwdData, new_password: e.target.value })}
                                    className="w-full mt-1 px-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none"
                                />
                            </div>
                            <div>
                                <label className="text-xs font-bold text-gray-400 uppercase">确认新密码</label>
                                <input
                                    type="password"
                                    value={pwdData.confirm_password}
                                    onChange={(e) => setPwdData({ ...pwdData, confirm_password: e.target.value })}
                                    className="w-full mt-1 px-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none"
                                />
                            </div>
                        </div>

                        <div className="flex gap-3 mt-8">
                            <button
                                onClick={handlePasswordChange}
                                className="flex-1 py-3 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700 transition-colors"
                            >
                                确认修改
                            </button>
                            <button
                                onClick={closePwdModal}
                                className="flex-1 py-3 bg-gray-100 text-gray-500 rounded-xl font-bold hover:bg-gray-200 transition-colors"
                            >
                                取消
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>


    );
};

export default ProfilePage;