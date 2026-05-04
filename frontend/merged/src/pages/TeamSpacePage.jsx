import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Users, LayoutDashboard, Shield, User, Loader2, Plus, ArrowUpCircle, ArrowDownCircle, ChevronDown, Trash2 } from 'lucide-react';
import PageTransition from '../components/PageTransition';
import { 
    getTeamDetail, 
    getTeamTasks, 
    getTeamTaskTags, 
    addTeamMember, 
    updateMemberRole, 
    createTeamTask, 
    updateTeamTask, 
    deleteTeamTask, 
    deleteTeam,
    createTeamTagApi,
    deleteTeamTagApi
} from '../api/teams';
import { getUserProfileApi } from '../api/users';
import TaskCard from '../components/TaskCard';
import TaskModal from '../components/TaskModal';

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
    
    // User Context
    const [currentUser, setCurrentUser] = useState(null);

    // Team State
    const [teamData, setTeamData] = useState(null);
    const [members, setMembers] = useState([]);
    const [tasks, setTasks] = useState([]);
    const [taskTags, setTaskTags] = useState([]);

    // 与个人任务页同构的查询参数
    const [queryConfig, setQueryConfig] = useState({
        tag_id: null,
        sort_by: 'created_at',
        order: 'desc',
    });
    const [currentPage, setCurrentPage] = useState(1);
    const [pageSize] = useState(9);
    const [totalPages, setTotalPages] = useState(1);

    const currentUserRole = members.find(m => m.id === currentUser?.id)?.role?.toLowerCase() || 'member';

    
    // Load state
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [pageNotice, setPageNotice] = useState(null); // { type: 'error'|'success'|'info', text: string }

    // Add Member State
    const [isAddingMember, setIsAddingMember] = useState(false);
    const [newMemberUsername, setNewMemberUsername] = useState('');
    const [inviteError, setInviteError] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    // Task Modal State
    const [taskModalConfig, setTaskModalConfig] = useState({
        isOpen: false,
        mode: 'view', // 'create', 'view', 'edit'
        taskData: null
    });

    // Team Tags Management State
    const [isManagingTags, setIsManagingTags] = useState(false);
    const [newTagData, setNewTagData] = useState({ name: '', color: '#10b981' });
    const [isCreatingTag, setIsCreatingTag] = useState(false);

    const canManageTeamTasks = currentUserRole === 'admin' || currentUserRole === 'owner';

    const fetchTeamTasks = async (customPage = currentPage) => {
        const params = {
            page: customPage,
            size: pageSize,
            ...queryConfig
        };
        const tasksRes = await getTeamTasks(teamId, params).catch(() => []);
        const tasksData = tasksRes?.items || tasksRes?.tasks || (Array.isArray(tasksRes) ? tasksRes : []);
        setTasks(tasksData);
        setTotalPages(tasksRes?.pages || 1);
    };

    const refreshTeamData = async () => {
        try {
            const teamDetailRes = await getTeamDetail(teamId);
            const detail = teamDetailRes?.team || teamDetailRes;
            setTeamData(detail);
            setMembers(detail?.members || []);
        } catch (err) {
            console.error("刷新团队数据失败:", err);
        }
    };

    useEffect(() => {
        const fetchTeamSpaceData = async () => {
            setIsLoading(true);
            setError(null);
            try {
                // 并发获取：团队详情、该团队任务列表、当前登录用户的资料(用于本地权限比对校验)
                const [teamDetailRes, tasksRes, userRes] = await Promise.all([
                    getTeamDetail(teamId),
                    getTeamTasks(teamId, {
                        page: currentPage,
                        size: pageSize,
                        ...queryConfig
                    }).catch(() => []), // 容错处理任务接口
                    getUserProfileApi().catch(() => null) // 避免身份兜底造成误判权限
                ]);
                
                setCurrentUser(userRes);

                // 处理团队基本信息和成员
                const detail = teamDetailRes?.team || teamDetailRes;
                setTeamData(detail);
                setMembers(detail?.members || []);
                
                // 处理任务
                const tasksData = tasksRes?.items || tasksRes?.tasks || (Array.isArray(tasksRes) ? tasksRes : []);
                setTasks(tasksData);
                setTotalPages(tasksRes?.pages || 1);
                
            } catch (err) {
                console.error("加载团队空间失败:", err);
                setError(err.response?.data?.message || "无法加载团队数据，请检查网络或确认所在的团队");
            } finally {
                setIsLoading(false);
            }
        };

        const loadTags = async () => {
            try {
                const tagsRes = await getTeamTaskTags(teamId);
                setTaskTags(tagsRes || []);
            } catch (err) {
                setTaskTags([]);
            }
        };

        fetchTeamSpaceData();
        loadTags();
    }, [teamId, currentPage, pageSize, queryConfig]);

    const handleCreateTag = async (e) => {
        e.preventDefault();
        if (!newTagData.name.trim()) return;
        setIsCreatingTag(true);
        try {
            await createTeamTagApi(teamId, newTagData);
            setNewTagData({ name: '', color: '#10b981' });
            // 重新加载标签列表
            const tagsRes = await getTeamTaskTags(teamId);
            setTaskTags(tagsRes || []);
            setPageNotice({ type: 'success', text: '团队标签创建成功' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.response?.data?.error || '创建标签失败' });
        } finally {
            setIsCreatingTag(false);
        }
    };

    const handleDeleteTag = async (tagId) => {
        if (!window.confirm('确定要删除此团队标签吗？相关任务将变为“无标签”。')) return;
        try {
            await deleteTeamTagApi(teamId, tagId);
            const tagsRes = await getTeamTaskTags(teamId);
            setTaskTags(tagsRes || []);
            setPageNotice({ type: 'success', text: '标签已删除' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.response?.data?.error || '删除标签失败' });
        }
    };

    // Clear page notice on route change or team switch
    useEffect(() => {
        return () => setPageNotice(null);
    }, [teamId]);

    useEffect(() => {
        setCurrentPage(1);
    }, [queryConfig]);

    // Role Management Action Handler
    const handleUpdateRole = async (memberId, newRole) => {
        if (currentUserRole !== 'owner') return; // Guard clause
        try {
            await updateMemberRole(teamId, memberId, { role: newRole });
            await refreshTeamData();
        } catch (err) {
            setPageNotice({ type: 'error', text: err.response?.data?.message || "修改角色失败" });
        }
    };

    const handleAddMember = async (e) => {
        e.preventDefault();
        const username = newMemberUsername.trim();
        if (!username) return;

        // 本地校验：不能添加自己、不能添加已存在的成员
        if (currentUser && username === currentUser.username) {
            setInviteError('你已有此团队身份，无法将自己添加为成员');
            return;
        }

        if (members.some(m => String(m.username).toLowerCase() === String(username).toLowerCase())) {
            setInviteError('该成员已在团队中，无需重复添加');
            return;
        }

        setIsSubmitting(true);
        setInviteError('');
        try {
            await addTeamMember(teamId, { username });
            setNewMemberUsername('');
            setIsAddingMember(false);
            await refreshTeamData();
        } catch (err) {
            const serverMsg = err?.response?.data?.message || err?.data?.error || err?.message || '';
            let friendly = '添加成员失败，请稍后重试';
            if (/不存在|未找到|not found/i.test(serverMsg)) friendly = '未找到该用户，请检查用户名是否正确';
            else if (/已存在|already exists|already/i.test(serverMsg)) friendly = '该成员已在团队中，无需重复添加';
            else if (/自己|cannot add yourself|不能添加自己/i.test(serverMsg)) friendly = '不能将自己添加为成员';
            else if (serverMsg) friendly = serverMsg;

            setInviteError(friendly);
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleTaskSave = async () => {
        const taskToSubmit = taskModalConfig.taskData;
        if (!taskToSubmit) return;

        const isCreateMode = taskModalConfig.mode === 'create';
        const isEditMode = taskModalConfig.mode === 'edit';

        // Guard Code: 创建任务仅 Owner/Admin
        if (isCreateMode && !canManageTeamTasks) {
            setPageNotice({ type: 'error', text: '无权限：仅 Owner/Admin 可创建团队任务' });
            return;
        }

        // Guard Code: 编辑任务允许 Owner/Admin 全量编辑，Member 仅更新状态
        if (isEditMode && !canManageTeamTasks && currentUserRole !== 'member') {
            setPageNotice({ type: 'error', text: '无权限：当前角色不可编辑团队任务' });
            return;
        }

        // Task-level Guard: Member 仅可更新分配给自己的任务状态
        if (isEditMode && currentUserRole === 'member') {
            if (!currentUser?.id) {
                setPageNotice({ type: 'error', text: '无法确认当前身份，请刷新页面后重试' });
                return;
            }
            if (String(taskToSubmit.assignee_id) !== String(currentUser.id)) {
                setPageNotice({ type: 'error', text: '无权限：Member 仅可更新分配给自己的任务状态' });
                return;
            }
        }

        if (isCreateMode && !taskToSubmit.title?.trim()) return;

        const taskId = taskToSubmit.id;
        const submitData = (isEditMode && !canManageTeamTasks)
            ? { status: taskToSubmit.status }
            : {
                ...taskToSubmit,
                deadline: taskToSubmit.deadline ? taskToSubmit.deadline.replace(' ', 'T') : null
            };

        try {
            if (taskModalConfig.mode === 'create') {
                await createTeamTask(teamId, submitData);
            } else if (taskModalConfig.mode === 'edit') {
                await updateTeamTask(
                    teamId,
                    taskId,
                    submitData,
                    currentUserRole === 'member' ? { member_scope: 'self_assigned' } : {}
                );
            }
            setTaskModalConfig(prev => ({ ...prev, isOpen: false }));
            await fetchTeamTasks();
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.response?.data?.message || '保存任务失败，请检查网络' });
        }
    };

    const handleTaskDelete = async (taskId) => {
        if (!taskId) return;

        // Guard Code: 团队任务删除仅允许 Owner/Admin
        if (!canManageTeamTasks) {
            setPageNotice({ type: 'error', text: '无权限：仅 Owner/Admin 可删除团队任务' });
            return;
        }

        const confirmed = window.confirm('确认要删除该团队任务吗？此操作不可撤销。');
        if (!confirmed) return;

        try {
            await deleteTeamTask(teamId, taskId);
            setTaskModalConfig(prev => ({ ...prev, isOpen: false }));
            await fetchTeamTasks();
        } catch (err) {
            setPageNotice({ type: 'error', text: err.response?.data?.message || '删除任务失败，请稍后重试' });
        }
    };

    const handleDeleteTeam = async () => {
        if (currentUserRole !== 'owner') return;
        if (!confirm('确定要删除此团队吗？此操作将删除团队中的所有数据和成员，且不可恢复。')) return;
        try {
            await deleteTeam(teamId);
            navigate('/teams');
        } catch (err) {
            setPageNotice({ type: 'error', text: err.response?.data?.message || '删除团队失败' });
        }
    };

    const renderMembersTab = () => (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">团队成员</h3>
                    <p className="text-sm text-gray-500 mt-1">管理团队内的所有人员与权限分配</p>
                </div>
                {/* 仅 Owner 可邀请新成员 */}
                {currentUserRole === 'owner' && (
                    <button 
                        onClick={() => setIsAddingMember(true)}
                        className="flex items-center px-4 py-2 bg-emerald-50 text-emerald-600 rounded-lg font-bold hover:bg-emerald-100 transition-colors border border-emerald-100"
                    >
                        <Plus size={18} className="mr-1" />
                        邀请成员
                    </button>
                )}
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
                                    {currentUserRole === 'owner' ? (
                                        member.id !== currentUser?.id ? (
                                            <div className="flex justify-end space-x-2">
                                                {member.role?.toLowerCase() === 'admin' ? (
                                                    <button 
                                                        onClick={() => handleUpdateRole(member.id, 'Member')}
                                                        className="flex items-center text-orange-500 hover:bg-orange-50 px-2 py-1 rounded-md transition-colors"
                                                        title="降级为普通成员"
                                                    >
                                                        <ArrowDownCircle size={16} className="mr-1" />
                                                        设为成员
                                                    </button>
                                                ) : (
                                                    <button 
                                                        onClick={() => handleUpdateRole(member.id, 'Admin')}
                                                        className="flex items-center text-blue-600 hover:bg-blue-50 px-2 py-1 rounded-md transition-colors"
                                                        title="提升为管理员"
                                                    >
                                                        <ArrowUpCircle size={16} className="mr-1" />
                                                        设为管理
                                                    </button>
                                                )}
                                                {/* 未来可补充 Kick 按钮移除成员逻辑 */}
                                            </div>
                                        ) : (
                                            <span className="text-gray-400 text-xs italic">— 本人 —</span>
                                        )
                                    ) : (
                                        <span className="text-gray-400 text-xs italic">仅拥有者可用</span>
                                    )}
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

    const renderPageNotice = () => {
        if (!pageNotice) return null;
        const base = 'rounded-lg p-3 mb-4 text-sm flex justify-between items-start';
        const styles = pageNotice.type === 'success'
            ? 'bg-emerald-50 text-emerald-700 border border-emerald-100'
            : pageNotice.type === 'info'
            ? 'bg-blue-50 text-blue-700 border border-blue-100'
            : 'bg-red-50 text-red-700 border border-red-100';
        return (
            <div className={`${base} ${styles}`}>
                <div className="flex-1">{pageNotice.text}</div>
                <button onClick={() => setPageNotice(null)} className="ml-4 text-gray-500 hover:text-gray-700">✕</button>
            </div>
        );
    };

    const renderTasksTab = () => (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6 min-h-[400px]">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">团队任务看板</h3>
                    <p className="text-sm text-gray-500 mt-1">查看与管理团队内的共享流转任务</p>
                </div>
                {(currentUserRole === 'admin' || currentUserRole === 'owner') && (
                    <button
                        onClick={() => {
                            setTaskModalConfig({
                                isOpen: true,
                                mode: 'create',
                                taskData: { title: '', description: '', status: 'pending', priority: 'medium', deadline: '' }
                            });
                        }}
                        className="flex items-center px-4 py-2 bg-emerald-600 text-white rounded-lg font-bold hover:bg-emerald-700 transition-colors shadow-sm"
                    >
                        <Plus size={18} className="mr-1" />
                        创建任务
                    </button>
                )}
                {currentUserRole === 'owner' && (
                    <button
                        onClick={() => setIsManagingTags(true)}
                        className="flex items-center px-4 py-2 bg-white text-emerald-600 border border-emerald-600 rounded-lg font-bold hover:bg-emerald-50 transition-colors shadow-sm ml-2"
                    >
                        <Tag size={18} className="mr-1" />
                        管理标签
                    </button>
                )}
            </div>

            {/* 与个人任务页同构的过滤与排序 */}
            <div className="mb-6 space-y-4">
                <div className="flex items-center space-x-2 overflow-x-auto pb-2">
                    <button
                        onClick={() => setQueryConfig({ ...queryConfig, tag_id: null })}
                        className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all ${
                            queryConfig.tag_id === null ? 'bg-emerald-600 text-white shadow-md' : 'bg-white text-gray-600 border hover:bg-gray-50'
                        }`}
                    >
                        全部
                    </button>
                    <button
                        onClick={() => setQueryConfig({ ...queryConfig, tag_id: 0 })}
                        className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all ${
                            queryConfig.tag_id === 0 ? 'bg-gray-800 text-white shadow-md' : 'bg-white text-gray-600 border hover:bg-gray-50'
                        }`}
                    >
                        无标签
                    </button>
                    {taskTags.map(tag => (
                        <button
                            key={tag.id}
                            onClick={() => setQueryConfig({ ...queryConfig, tag_id: tag.id })}
                            className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all border ${
                                queryConfig.tag_id === tag.id ? 'shadow-md scale-105' : 'opacity-70 hover:opacity-100'
                            }`}
                            style={{
                                backgroundColor: queryConfig.tag_id === tag.id ? tag.color : 'white',
                                color: queryConfig.tag_id === tag.id ? 'white' : tag.color,
                                borderColor: tag.color
                            }}
                        >
                            {tag.name}
                        </button>
                    ))}
                </div>

                <div className="flex items-center justify-between bg-gray-50 p-2 rounded-xl border border-gray-100">
                    <div className="flex items-center space-x-4">
                        <span className="text-xs font-bold text-gray-400 uppercase ml-2">排序方式</span>
                        <select
                            value={queryConfig.sort_by}
                            onChange={(e) => setQueryConfig({ ...queryConfig, sort_by: e.target.value })}
                            className="text-sm font-medium text-gray-700 outline-none bg-transparent cursor-pointer"
                        >
                            <option value="created_at">创建时间</option>
                            <option value="priority">优先级</option>
                            <option value="status">任务状态</option>
                            <option value="deadline">截止日期</option>
                        </select>
                    </div>

                    <button
                        onClick={() => setQueryConfig({
                            ...queryConfig,
                            order: queryConfig.order === 'desc' ? 'asc' : 'desc'
                        })}
                        className="flex items-center space-x-1 px-3 py-1 hover:bg-white rounded-lg transition-colors text-emerald-600 font-bold text-xs"
                    >
                        <span>{queryConfig.order === 'desc' ? '降序' : '升序'}</span>
                        <ChevronDown size={14} className={`transition-transform ${queryConfig.order === 'asc' ? 'rotate-180' : ''}`} />
                    </button>
                </div>
            </div>
            
            {tasks.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {tasks.map(task => (
                        <TaskCard 
                            key={task.id} 
                            task={task} 
                            onCardClick={() => {
                                const canMemberEditThisTask =
                                    currentUserRole === 'member' &&
                                    String(task.assignee_id) === String(currentUser?.id);
                                setTaskModalConfig({
                                    isOpen: true,
                                    mode: (canManageTeamTasks || canMemberEditThisTask) ? 'edit' : 'view',
                                        taskData: { ...task }
                                });
                            }} 
                            isManagementMode={false} // 使用常规模式来显示悬浮操作按钮
                            hideActions={!canManageTeamTasks}
                            isSelected={false} 
                            onSelectChange={() => {}} 
                            onEditClick={() => {
                                if (!canManageTeamTasks) {
                                    setPageNotice({ type: 'error', text: '无权限：仅 Owner/Admin 可编辑团队任务' });
                                    return;
                                }
                                setTaskModalConfig({
                                    isOpen: true,
                                    mode: 'edit',
                                        taskData: { ...task }
                                });
                            }}
                            onDeleteClick={handleTaskDelete}
                        />
                    ))}
                </div>
            ) : (
                <div className="flex flex-col items-center justify-center h-48 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                    <LayoutDashboard size={40} className="text-gray-300 mb-3" />
                    <p className="text-gray-500 font-medium">该团队暂时没有协作任务</p>
                </div>
            )}

            <div className="mt-6 flex items-center justify-end space-x-4">
                <button
                    disabled={currentPage === 1 || isLoading}
                    onClick={() => setCurrentPage(prev => prev - 1)}
                    className="p-2 border rounded-lg hover:bg-gray-50 disabled:opacity-30"
                >
                    上一页
                </button>
                <span className="text-sm font-bold text-gray-700">{currentPage} / {totalPages}</span>
                <button
                    disabled={currentPage === totalPages || isLoading}
                    onClick={() => setCurrentPage(prev => prev + 1)}
                    className="p-2 border rounded-lg hover:bg-gray-50 disabled:opacity-30"
                >
                    下一页
                </button>
            </div>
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
                                    {currentUserRole === 'owner' && (
                                        <button
                                            onClick={handleDeleteTeam}
                                            className="ml-2 p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                                            title="删除团队"
                                        >
                                            <Trash2 size={16} />
                                        </button>
                                    )}
                                </h1>
                                <p className="text-gray-500 mt-1">创建于: {teamData?.created_at ? new Date(teamData.created_at).toLocaleDateString() : '未知时间'}</p>
                            </div>
                        </div>
                    </div>

                    {/* 页面提示区 */}
                    {renderPageNotice()}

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

            {/* 邀请/添加成员弹窗 */}
            {isAddingMember && (
                <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-gray-900/50 backdrop-blur-sm">
                    <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl border border-gray-100">
                        <div className="flex justify-between items-center mb-6">
                            <h3 className="text-xl font-bold text-gray-800">添加团队成员</h3>
                            <button 
                                onClick={() => setIsAddingMember(false)}
                                className="text-gray-400 hover:text-gray-600 transition-colors"
                            >
                                ✕
                            </button>
                        </div>
                        
                        <form onSubmit={handleAddMember}>
                            <div className="mb-6">
                                <label htmlFor="username" className="block text-sm font-semibold text-gray-700 mb-2">
                                    目标用户的 Username
                                </label>
                                <input 
                                    id="username"
                                    type="text" 
                                    value={newMemberUsername}
                                    onChange={(e) => { setNewMemberUsername(e.target.value); setInviteError(''); }}
                                    placeholder="输入要添加的系统用户名" 
                                    className="w-full px-4 py-2 border border-gray-300 rounded-xl focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 transition-all outline-none"
                                    autoFocus
                                    required
                                />
                                {inviteError ? (
                                    <p className="text-sm text-red-500 mt-2">{inviteError}</p>
                                ) : (
                                    <p className="text-xs text-gray-400 mt-2">
                                        通过用户名精确搜索。新拉入的成员默认为 Member 权限，您可以在加入后调整他们的角色。
                                    </p>
                                )}
                            </div>
                            
                            <div className="flex justify-end space-x-3">
                                <button 
                                    type="button"
                                    onClick={() => setIsAddingMember(false)}
                                    className="px-4 py-2 text-gray-600 bg-gray-100 hover:bg-gray-200 rounded-lg font-semibold transition-colors"
                                    disabled={isSubmitting}
                                >
                                    取消
                                </button>
                                <button 
                                    type="submit"
                                    disabled={isSubmitting || !newMemberUsername.trim() || !!inviteError}
                                    className="px-4 py-2 text-white bg-emerald-600 hover:bg-emerald-700 disabled:bg-emerald-300 rounded-lg font-bold shadow-md transition-all flex items-center"
                                >
                                    {isSubmitting ? (
                                        <>
                                            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                                            邀请中...
                                        </>
                                    ) : '发送邀请'}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            <TaskModal
                isOpen={taskModalConfig.isOpen}
                onClose={() => setTaskModalConfig(prev => ({ ...prev, isOpen: false }))}
                mode={taskModalConfig.mode}
                task={taskModalConfig.taskData}
                setTask={(newTaskData) => setTaskModalConfig(prev => ({ ...prev, taskData: newTaskData }))}
                onSave={handleTaskSave}
                onDelete={() => handleTaskDelete(taskModalConfig.taskData?.id)}
                allTags={taskTags} // 传入团队标签
                isTeamTask={true}
                teamMembers={members}
                currentUserRole={currentUserRole}
                currentUserId={currentUser?.id}
            />

            {/* Team Tag Management Modal */}
            {isManagingTags && (
                <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                    <div className="bg-white rounded-2xl shadow-xl w-full max-w-md overflow-hidden">
                        <div className="px-6 py-4 bg-gray-50 border-b border-gray-100 flex justify-between items-center">
                            <h3 className="font-bold text-gray-800 flex items-center gap-2">
                                <Tag size={18} className="text-emerald-600" />
                                管理团队标签
                            </h3>
                            <button onClick={() => setIsManagingTags(false)} className="text-gray-400 hover:text-gray-600 transition-colors">
                                <X size={20} />
                            </button>
                        </div>
                        
                        <div className="p-6">
                            {/* Create Tag Form */}
                            <form onSubmit={handleCreateTag} className="mb-6 bg-emerald-50/50 p-4 rounded-xl border border-emerald-100">
                                <h4 className="text-xs font-bold text-emerald-800 uppercase tracking-wider mb-3">新增团队标签</h4>
                                <div className="flex gap-2">
                                    <input
                                        type="text"
                                        placeholder="标签名称"
                                        value={newTagData.name}
                                        onChange={e => setNewTagData({ ...newTagData, name: e.target.value })}
                                        className="flex-1 px-3 py-2 border rounded-lg text-sm bg-white outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                                        maxLength={10}
                                    />
                                    <input
                                        type="color"
                                        value={newTagData.color}
                                        onChange={e => setNewTagData({ ...newTagData, color: e.target.value })}
                                        className="w-10 h-10 p-1 bg-white border rounded-lg cursor-pointer"
                                    />
                                    <button
                                        type="submit"
                                        disabled={isCreatingTag || !newTagData.name.trim()}
                                        className="px-4 py-2 bg-emerald-600 text-white rounded-lg font-bold hover:bg-emerald-700 disabled:bg-emerald-300 transition-all flex items-center"
                                    >
                                        {isCreatingTag ? <Loader2 size={16} className="animate-spin" /> : <Plus size={18} />}
                                    </button>
                                </div>
                            </form>

                            {/* Tag List */}
                            <div className="space-y-2 max-h-60 overflow-y-auto pr-2">
                                {taskTags.length > 0 ? (
                                    taskTags.map(tag => (
                                        <div key={tag.id} className="flex items-center justify-between p-3 bg-white border rounded-xl hover:shadow-sm transition-all group">
                                            <div className="flex items-center gap-3">
                                                <div className="w-4 h-4 rounded-full" style={{ backgroundColor: tag.color }}></div>
                                                <span className="font-medium text-gray-700">{tag.name}</span>
                                            </div>
                                            <button
                                                onClick={() => handleDeleteTag(tag.id)}
                                                className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors opacity-0 group-hover:opacity-100"
                                            >
                                                <X size={16} />
                                            </button>
                                        </div>
                                    ))
                                ) : (
                                    <div className="text-center py-8 text-gray-400 italic text-sm">
                                        暂无团队共享标签
                                    </div>
                                )}
                            </div>
                        </div>

                        <div className="px-6 py-4 bg-gray-50 border-t border-gray-100 text-right">
                            <button
                                onClick={() => setIsManagingTags(false)}
                                className="px-5 py-2 bg-white border border-gray-200 text-gray-700 font-bold rounded-xl hover:bg-gray-100 transition-all"
                            >
                                完成
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </PageTransition>
    );
};

export default TeamSpacePage;
