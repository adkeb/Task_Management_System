import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Users, LayoutDashboard, ArrowLeft, Plus, Trash2, LogOut } from 'lucide-react';
import PageTransition from '../components/PageTransition';
import { getMyTeams, createTeam, deleteTeam, leaveTeam } from '../api/teams';
import { getUserProfileApi } from '../api/users';

const RoleBadge = ({ role }) => {
    switch(role?.toLowerCase()) {
        case 'owner':
            return <span className="px-2 py-1 bg-purple-100 text-purple-700 rounded-md text-xs font-bold border border-purple-200 shadow-sm">Owner</span>;
        case 'admin':
            return <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded-md text-xs font-bold border border-blue-200 shadow-sm">Admin</span>;
        case 'member':
            return <span className="px-2 py-1 bg-gray-100 text-gray-700 rounded-md text-xs font-bold border border-gray-200 shadow-sm">Member</span>;
        default:
            return <span className="px-2 py-1 bg-gray-100 text-gray-500 rounded-md text-xs font-bold">{role || 'Unknown'}</span>;
    }
};

const TeamsPage = () => {
    const navigate = useNavigate();
    const [teams, setTeams] = useState([]);
    const [isLoading, setIsLoading] = useState(true);
    const [userInfo, setUserInfo] = useState(null);

    // 创建团队的弹窗状态
    const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
    const [newTeamName, setNewTeamName] = useState('');
    const [createTeamError, setCreateTeamError] = useState('');
    const [isCreating, setIsCreating] = useState(false);

    const fetchTeams = async () => {
        setIsLoading(true);
        try {
            const teamsRes = await getMyTeams();
            const teamsData = Array.isArray(teamsRes) ? teamsRes : (teamsRes?.teams || []);
            setTeams(teamsData);
        } catch (error) {
            console.error('刷新团队列表失败:', error);
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        const fetchInitData = async () => {
            try {
                const userRes = await getUserProfileApi();
                setUserInfo(userRes);
                await fetchTeams();
            } catch (error) {
                console.error('获取团队页面数据失败:', error);
            }
        };
        fetchInitData();
    }, []);

    const handleCreateTeam = async (e) => {
        e.preventDefault();
        const trimmedTeamName = newTeamName.trim();
        if (!trimmedTeamName) return;

        const normalizedTeamName = trimmedTeamName.toLowerCase();
        const nameAlreadyExists = teams.some(team => (team.name || '').trim().toLowerCase() === normalizedTeamName);
        if (nameAlreadyExists) {
            setCreateTeamError('团队名称已存在，请换一个名称');
            return;
        }

        setIsCreating(true);
        setCreateTeamError('');
        try {
            await createTeam({ name: trimmedTeamName });
            setNewTeamName('');
            setIsCreateModalOpen(false);
            await fetchTeams();
        } catch (error) {
            console.error('创建团队失败:', error);
            const message = error.response?.data?.message || error.response?.data?.error || '创建团队失败';
            setCreateTeamError(message);
        } finally {
            setIsCreating(false);
        }
    };

    const handleDeleteTeam = async (e, teamId) => {
        e.stopPropagation();
        if (!confirm('确定要删除此团队吗？此操作将删除团队中的所有数据和成员，且不可恢复。')) return;
        try {
            await deleteTeam(teamId);
            await fetchTeams();
        } catch (error) {
            console.error('删除团队失败:', error);
            alert(error.response?.data?.message || '删除团队失败');
        }
    };

    const handleLeaveTeam = async (e, teamId) => {
        e.stopPropagation();
        if (!confirm('确定要退出此团队吗？')) return;
        try {
            await leaveTeam(teamId);
            await fetchTeams();
        } catch (error) {
            console.error('退出团队失败:', error);
            alert(error.response?.data?.message || '退出团队失败');
        }
    };

    return (
        <PageTransition>
            <div className="min-h-screen bg-gray-50 p-4 md:p-8 text-left">
                <div className="max-w-6xl mx-auto">
                    {/* Header 区域 */}
                    <div className="flex flex-col md:flex-row md:items-center justify-between mb-8 gap-4">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => navigate('/tasks')}
                                className="p-2 text-gray-500 hover:text-gray-800 hover:bg-gray-200 rounded-lg transition-colors border border-transparent hover:border-gray-300"
                                title="返回任务大厅"
                            >
                                <ArrowLeft size={24} />
                            </button>
                            <h1 className="text-2xl md:text-3xl font-bold text-gray-800 flex items-center gap-2">
                                <Users className="text-emerald-600" />
                                我的团队
                            </h1>
                        </div>

                        <div className="flex items-center space-x-4">
                            {userInfo && (
                                <div className="flex items-center space-x-3 bg-white p-1 pr-4 rounded-full shadow-sm border border-gray-200 hover:border-gray-300 transition-colors cursor-default">
                                    <img
                                        src={userInfo.avatar_url || '/default-avatar.jpg'}
                                        alt="avatar"
                                        className="w-8 h-8 rounded-full border border-gray-100 object-cover shadow-sm"
                                    />
                                    <span className="text-sm font-bold text-gray-700">{userInfo.nickname || userInfo.username}</span>
                                </div>
                            )}
                            <button
                                onClick={() => setIsCreateModalOpen(true)}
                                className="flex items-center space-x-2 bg-emerald-600 text-white px-4 py-2 rounded-lg hover:bg-emerald-700 transition-colors shadow-sm font-bold"
                            >
                                <Plus size={20} />
                                <span className="hidden md:inline">创建团队</span>
                            </button>
                        </div>
                    </div>

                    {/* 团队列表区域 */}
                    {isLoading ? (
                        <div className="flex justify-center items-center h-64">
                            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-600"></div>
                        </div>
                    ) : teams.length === 0 ? (
                        <div className="flex flex-col items-center justify-center bg-white rounded-2xl shadow-sm border border-gray-200 p-12 text-center">
                            <div className="bg-gray-50 p-4 rounded-full mb-4">
                                <Users size={48} className="text-gray-400" />
                            </div>
                            <h3 className="text-lg font-bold text-gray-800 mb-2">暂无团队</h3>
                            <p className="text-gray-500 mb-6 max-w-md">
                                您当前还没有加入任何团队。您可以等待 Owner 邀请您加入，或者在下一步中主动创建一个新的团队！
                            </p>
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {teams.map(team => (
                                <div
                                    key={team.id}
                                    onClick={() => navigate(`/teams/${team.id}`)}
                                    className="bg-white p-6 rounded-2xl shadow-sm hover:shadow-md transition-all cursor-pointer border border-gray-200 hover:border-emerald-300 group flex flex-col h-full transform hover:-translate-y-1"
                                >
                                    <div className="flex justify-between items-start mb-4">
                                        <div className="flex items-center space-x-3">
                                            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-600 flex items-center justify-center text-white font-bold text-2xl shadow-inner">
                                                {team.name ? team.name.charAt(0).toUpperCase() : 'T'}
                                            </div>
                                            <div className="flex-1">
                                                <h3 className="font-bold text-gray-800 text-lg group-hover:text-emerald-600 transition-colors line-clamp-1">{team.name}</h3>
                                                <p className="text-xs text-gray-400 font-mono mt-0.5">Team ID: {team.id}</p>
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-2 flex-shrink-0">
                                            <RoleBadge role={team.role} />
                                            {team.role?.toLowerCase() === 'owner' && (
                                                <button
                                                    onClick={(e) => handleDeleteTeam(e, team.id)}
                                                    className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors opacity-0 group-hover:opacity-100"
                                                    title="删除团队"
                                                >
                                                    <Trash2 size={16} />
                                                </button>
                                            )}
                                            {team.role?.toLowerCase() !== 'owner' && (
                                                <button
                                                    onClick={(e) => handleLeaveTeam(e, team.id)}
                                                    className="p-1.5 text-gray-400 hover:text-orange-600 hover:bg-orange-50 rounded-lg transition-colors opacity-0 group-hover:opacity-100"
                                                    title="退出团队"
                                                >
                                                    <LogOut size={16} />
                                                </button>
                                            )}
                                        </div>
                                    </div>

                                    <div className="mt-auto pt-4 border-t border-gray-100 flex items-center justify-between text-sm">
                                        <span className="text-gray-500 font-medium group-hover:text-emerald-600 transition-colors">
                                            进入团队空间
                                        </span>
                                        <div className="bg-gray-50 p-1.5 rounded-lg group-hover:bg-emerald-50 transition-colors">
                                            <LayoutDashboard size={18} className="text-gray-400 group-hover:text-emerald-600 transition-colors" />
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* 创建团队弹窗 */}
                {isCreateModalOpen && (
                    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-gray-900/50 backdrop-blur-md">
                        <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl border border-gray-100">
                            <div className="flex justify-between items-center mb-6">
                                <h3 className="text-xl font-bold text-gray-800">创建新团队</h3>
                                <button 
                                    onClick={() => setIsCreateModalOpen(false)}
                                    className="text-gray-400 hover:text-gray-600 transition-colors"
                                >
                                    ✕
                                </button>
                            </div>
                            
                            <form onSubmit={handleCreateTeam}>
                                <div className="mb-6">
                                    <label htmlFor="teamName" className="block text-sm font-semibold text-gray-700 mb-2">
                                        团队名称 <span className="text-red-500">*</span>
                                    </label>
                                    <input 
                                        id="teamName"
                                        type="text" 
                                        value={newTeamName}
                                        onChange={(e) => {
                                            setNewTeamName(e.target.value);
                                            if (createTeamError) setCreateTeamError('');
                                        }}
                                        placeholder="例如：前后端协作A组" 
                                        className="w-full px-4 py-2 border border-gray-300 rounded-xl focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 transition-all outline-none"
                                        maxLength={64}
                                        autoFocus
                                        required
                                    />
                                    {createTeamError ? (
                                        <p className="text-sm text-red-500 mt-2">{createTeamError}</p>
                                    ) : (
                                        <p className="text-xs text-gray-400 mt-2">
                                            创建团队后，你将自动成为该团队的 Owner，并可邀请其他成员加入。
                                        </p>
                                    )}
                                </div>
                                
                                <div className="flex justify-end space-x-3">
                                    <button 
                                        type="button"
                                        onClick={() => setIsCreateModalOpen(false)}
                                        className="px-4 py-2 text-gray-600 bg-gray-100 hover:bg-gray-200 rounded-lg font-semibold transition-colors"
                                        disabled={isCreating}
                                    >
                                        取消
                                    </button>
                                    <button 
                                        type="submit"
                                        disabled={isCreating || !newTeamName.trim()}
                                        className="px-4 py-2 text-white bg-emerald-600 hover:bg-emerald-700 disabled:bg-emerald-300 rounded-lg font-bold shadow-md transition-all flex items-center"
                                    >
                                        {isCreating ? (
                                            <>
                                                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                                                创建中...
                                            </>
                                        ) : '确认创建'}
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                )}
            </div>
        </PageTransition>
    );
};

export default TeamsPage;
