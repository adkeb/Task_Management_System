import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Users, LayoutDashboard, Shield, User, Loader2 } from 'lucide-react';
import PageTransition from '../components/PageTransition';
import { getTeamDetail, getTeamTasks } from '../api/teams';

const RoleBadge = ({ role }) => {
    switch(role?.toLowerCase()) {
        case 'owner':
            return <span className="px-2 py-1 bg-purple-100 text-purple-700 rounded-md text-xs font-bold border border-purple-200">Owner</span>;
        case 'admin':
            return <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded-md text-xs font-bold border border-blue-200">Admin</span>;
        case 'member':
            return <span className="px-2 py-1 bg-gray-100 text-gray-700 rounded-md text-xs font-bold border border-gray-200">Member</span>;
        default:
            return <span className="px-2 py-1 bg-gray-100 text-gray-500 rounded-md text-xs font-bold">{role || 'Unknown'}</span>;
    }
};

const TeamSpacePage = () => {
    const { teamId } = useParams();
    const navigate = useNavigate();
    
    const [activeTab, setActiveTab] = useState('tasks'); // 'tasks' or 'members'
    
    // Team State
    const [teamData, setTeamData] = useState(null);
    const [members, setMembers] = useState([]);
    const [tasks, setTasks] = useState([]);
    
    // Load state
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchTeamSpaceData = async () => {
            setIsLoading(true);
            setError(null);
            try {
                // 并发获取团队详情与任务
                const [teamDetailRes, tasksRes] = await Promise.all([
                    getTeamDetail(teamId),
                    getTeamTasks(teamId).catch(() => []) // 容错处理任务接口
                ]);
                
                // 处理团队基本信息和成员
                // 根据后端可能的数据结构: { id, name, members: [...] }
                const detail = teamDetailRes?.team || teamDetailRes;
                setTeamData(detail);
                setMembers(detail?.members || []);
                
                // 处理任务
                const tasksData = tasksRes?.tasks || (Array.isArray(tasksRes) ? tasksRes : []);
                setTasks(tasksData);
                
            } catch (err) {
                console.error("加载团队空间失败:", err);
                setError(err.response?.data?.message || "无法加载团队数据，请检查网络或确认所在的团队");
            } finally {
                setIsLoading(false);
            }
        };

        fetchTeamSpaceData();
    }, [teamId]);

    const renderMembersTab = () => (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">团队成员</h3>
                    <p className="text-sm text-gray-500 mt-1">管理团队内的所有人员与权限分配</p>
                </div>
                {/* 预留: Commit 6 添加成员入口 */}
                <button className="hidden px-4 py-2 bg-emerald-50 text-emerald-600 rounded-lg font-bold hover:bg-emerald-100 transition-colors border border-emerald-100">
                    + 邀请成员
                </button>
            </div>
            
            <div className="overflow-hidden border border-gray-100 rounded-xl">
                <table className="min-w-full divide-y divide-gray-200 text-left">
                    <thead className="bg-gray-50">
                        <tr>
                            <th className="px-6 py-4 text-xs font-semibold text-gray-500 tracking-wider">成员</th>
                            <th className="px-6 py-4 text-xs font-semibold text-gray-500 tracking-wider">权限角色</th>
                            <th className="px-6 py-4 text-xs font-semibold text-gray-500 tracking-wider text-right">操作</th>
                        </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-100">
                        {members.length > 0 ? members.map((member) => (
                            <tr key={member.id} className="hover:bg-gray-50 transition-colors">
                                <td className="px-6 py-4 whitespace-nowrap">
                                    <div className="flex items-center">
                                        <div className="h-10 w-10 flex-shrink-0 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center font-bold">
                                            {member.username?.charAt(0).toUpperCase() || <User size={20} />}
                                        </div>
                                        <div className="ml-4">
                                            <div className="text-sm font-bold text-gray-800">{member.nickname || member.username}</div>
                                            <div className="text-xs text-gray-500 font-mono">@{member.username}</div>
                                        </div>
                                    </div>
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap">
                                    <RoleBadge role={member.role} />
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                                    {/* 预留: Commit 6 操作管理 */}
                                    <span className="text-gray-400 text-xs italic">仅拥有者可用</span>
                                </td>
                            </tr>
                        )) : (
                            <tr>
                                <td colSpan="3" className="px-6 py-12 text-center text-gray-500 bg-gray-50/50">
                                    暂无成员数据
                                </td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );

    const renderTasksTab = () => (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6 min-h-[400px]">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">团队任务看板</h3>
                    <p className="text-sm text-gray-500 mt-1">查看与管理团队内的共享流转任务</p>
                </div>
            </div>
            
            {tasks.length > 0 ? (
                <div className="text-center py-12 text-gray-500">
                    任务列表将在此处进行渲染... (将在后续步骤接入统一任务组件)
                </div>
            ) : (
                <div className="flex flex-col items-center justify-center h-48 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                    <LayoutDashboard size={40} className="text-gray-300 mb-3" />
                    <p className="text-gray-500 font-medium">该团队暂时没有协作任务</p>
                </div>
            )}
        </div>
    );

    if (isLoading) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <Loader2 className="animate-spin text-emerald-600" size={48} />
            </div>
        );
    }

    if (error) {
        return (
            <div className="min-h-screen bg-gray-50 p-8 flex flex-col items-center justify-center">
                <Shield size={64} className="text-red-400 mb-4" />
                <h2 className="text-2xl font-bold text-gray-800 mb-2">访问团队空间失败</h2>
                <p className="text-gray-500 mb-6">{error}</p>
                <button 
                    onClick={() => navigate('/teams')}
                    className="px-6 py-2 bg-emerald-600 text-white font-bold rounded-lg hover:bg-emerald-700"
                >
                    返回我的团队
                </button>
            </div>
        );
    }

    return (
        <PageTransition>
            <div className="min-h-screen bg-gray-50 p-4 md:p-8">
                <div className="max-w-6xl mx-auto">
                    {/* 头部导航与基本信息 */}
                    <div className="mb-8">
                        <button
                            onClick={() => navigate('/teams')}
                            className="flex items-center text-gray-500 hover:text-emerald-600 font-semibold mb-4 transition-colors w-fit"
                        >
                            <ArrowLeft size={18} className="mr-1" />
                            返回我的团队
                        </button>
                        
                        <div className="flex items-center space-x-4">
                            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-700 flex items-center justify-center text-white font-bold text-3xl shadow-lg">
                                {teamData?.name ? teamData.name.charAt(0).toUpperCase() : 'T'}
                            </div>
                            <div>
                                <h1 className="text-3xl font-bold text-gray-800 flex items-center gap-3">
                                    {teamData?.name || '未知团队'}
                                    <span className="text-xs font-mono bg-gray-200 text-gray-600 px-2 py-1 rounded-md">ID: {teamId}</span>
                                </h1>
                                <p className="text-gray-500 mt-1">创建于: {teamData?.created_at ? new Date(teamData.created_at).toLocaleDateString() : '未知时间'}</p>
                            </div>
                        </div>
                    </div>

                    {/* Tab 导航部分 */}
                    <div className="flex space-x-2 mb-6 border-b border-gray-200">
                        <button
                            onClick={() => setActiveTab('tasks')}
                            className={`px-6 py-3 font-bold text-sm tracking-wide border-b-2 transition-all ${
                                activeTab === 'tasks' 
                                ? 'border-emerald-600 text-emerald-600' 
                                : 'border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-100/50'
                            }`}
                        >
                            <div className="flex items-center space-x-2">
                                <LayoutDashboard size={18} />
                                <span>团队任务看板</span>
                            </div>
                        </button>
                        <button
                            onClick={() => setActiveTab('members')}
                            className={`px-6 py-3 font-bold text-sm tracking-wide border-b-2 transition-all ${
                                activeTab === 'members' 
                                ? 'border-emerald-600 text-emerald-600' 
                                : 'border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-100/50'
                            }`}
                        >
                            <div className="flex items-center space-x-2">
                                <Users size={18} />
                                <span>成员管理 ({members.length})</span>
                            </div>
                        </button>
                    </div>

                    {/* 主体功能区 */}
                    <div>
                        {activeTab === 'tasks' ? renderTasksTab() : renderMembersTab()}
                    </div>
                </div>
            </div>
        </PageTransition>
    );
};

export default TeamSpacePage;
