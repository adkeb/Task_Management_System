import React from 'react';
import { ListChecks, User, LogOut, ChevronDown, LayoutDashboard, Users } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const TaskHeader = ({
    username,
    avatarUrl,
    isManagementMode,
    setIsManagementMode,
    setSelectedIds,
    setModalConfig,
    isUserMenuOpen,
    setIsUserMenuOpen,
    handleLogout
}) => {
    const navigate = useNavigate();
    const displayAvatar = avatarUrl || '/default-avatar.jpg';
    return (
        <div className="flex justify-between items-center mb-4 md:mb-8">
            <h1 className="text-xl md:text-2xl font-bold text-gray-800">任务管理</h1>
            <div className="flex items-center space-x-2 md:space-x-4">
                {/* 团队入口 */}
                <button
                    onClick={() => navigate('/teams')}
                    className="flex items-center space-x-2 p-2 md:px-4 md:py-2 bg-emerald-50 text-emerald-600 rounded-lg border border-emerald-100 hover:bg-emerald-100 transition-all shadow-sm"
                    title="我的团队"
                >
                    <Users size={20} />
                    <span className="hidden md:inline font-bold">我的团队</span>
                </button>
                {/* 进入全景地图按钮 */}
                <button
                    onClick={() => navigate('/panorama')}
                    className="flex items-center space-x-2 p-2 md:px-4 md:py-2 bg-indigo-50 text-indigo-600 rounded-lg border border-indigo-100 hover:bg-indigo-100 transition-all shadow-sm"
                    title="全景空间"
                >
                    <LayoutDashboard size={20} />
                    <span className="hidden md:inline font-bold">全景地图</span>
                </button>

                <button
                    onClick={() => {
                        setIsManagementMode(!isManagementMode);
                        setSelectedIds([]);// 切换模式时清空选择
                    }}
                    className={`p-2 rounded-lg border transition-all ${isManagementMode ? 'bg-blue-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'}`}
                    title="管理模式"
                >
                    <ListChecks size={20} />
                </button>
                <button
                    onClick={() => setModalConfig({
                        isOpen: true,
                        mode: 'create',
                        taskData: { title: '', description: '', status: 'pending', priority: 'medium', deadline: '' }
                    })}
                    className="bg-blue-600 text-white p-2 md:px-4 md:py-2 rounded-lg hover:bg-blue-700 shadow-md flex items-center"
                >
                    <span className="text-xl font-bold md:hidden">+</span> {/* 手机端 */}
                    <span className="hidden md:inline">+ 创建新任务</span> {/* 电脑端 */}
                </button>

                {/* 用户主页入口 */}
                <div
                    onClick={() => navigate('/profile')}
                    className="flex items-center space-x-3 cursor-pointer hover:bg-gray-50 p-1 pr-3 rounded-full transition-all border border-transparent hover:border-gray-100"
                >
                    <img
                        src={displayAvatar}
                        alt="avatar"
                        className="w-10 h-10 rounded-full object-cover shadow-sm border-2 border-white"
                    />
                    <div className="hidden md:block">
                        <p className="text-sm font-bold text-gray-800 leading-none">{username}</p>
                        <p className="text-[10px] text-gray-400 mt-1 uppercase tracking-tighter">个人中心</p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default TaskHeader;