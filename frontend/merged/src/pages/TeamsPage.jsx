import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Users, LayoutDashboard, ArrowLeft } from 'lucide-react';
import PageTransition from '../components/PageTransition';
import { getMyTeams } from '../api/teams';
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

    useEffect(() => {
        const fetchInitData = async () => {
            try {
                const [userRes, teamsRes] = await Promise.all([
                    getUserProfileApi(),
                    getMyTeams()
                ]);
                setUserInfo(userRes);
                // 兼容后端的各种可能返回结构
                const teamsData = Array.isArray(teamsRes) ? teamsRes : (teamsRes?.teams || []);
                setTeams(teamsData);
            } catch (error) {
                console.error('获取团队页面数据失败:', error);
            } finally {
                setIsLoading(false);
            }
        };
        fetchInitData();
    }, []);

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
                                        {/* 角色标识 */}
                                        <div className="flex-shrink-0 ml-2">
                                            <RoleBadge role={team.role} />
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
            </div>
        </PageTransition>
    );
};

export default TeamsPage;
