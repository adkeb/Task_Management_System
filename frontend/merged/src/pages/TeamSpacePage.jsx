import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
    ArrowLeft, Users, LayoutDashboard, Shield, User, Loader2, Plus, 
    ArrowUpCircle, ArrowDownCircle, ChevronDown, Trash2, Tag, X, 
    Star, Crown, LogOut, AlertTriangle 
} from 'lucide-react';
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
    dissolveTeam,
    leaveTeam,
    removeTeamMember,
    ownerLeaveWithTransfer,
    getDeputyOwner,
    setDeputyOwner,
    removeDeputyOwner,
    getTeamTaskDependencies,
    addTeamTaskDependency,
    removeTeamTaskDependency,
    checkTeamTaskCircularDependency
} from '../api/teams';
import { getUserProfileApi } from '../api/users';
import TaskCard from '../components/TaskCard';
import TaskModal from '../components/TaskModal';
import DependencyManager from '../components/DependencyManager';
import OwnerTransferModal from '../components/OwnerTransferModal';
import TaskDeleteConfirm from '../components/TaskDeleteConfirm';
import { SPECIAL_TAGS } from '../constants';

const RoleBadge = ({ role }) => {
    switch (role?.toLowerCase()) {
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

    const [activeTab, setActiveTab] = useState('tasks');

    // User Context
    const [currentUser, setCurrentUser] = useState(null);

    // Team State
    const [teamData, setTeamData] = useState(null);
    const [members, setMembers] = useState([]);
    const [tasks, setTasks] = useState([]);
    const [taskTags, setTaskTags] = useState([]);
    const [deputyOwner, setDeputyOwner] = useState(null);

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
    const [pageNotice, setPageNotice] = useState(null);

    // Add Member State
    const [isAddingMember, setIsAddingMember] = useState(false);
    const [newMemberUsername, setNewMemberUsername] = useState('');
    const [inviteError, setInviteError] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    // Task Modal State
    const [taskModalConfig, setTaskModalConfig] = useState({
        isOpen: false,
        mode: 'view',
        taskData: null
    });

    // Team Tags Management State
    const [isManagingTags, setIsManagingTags] = useState(false);
    const [newTagData, setNewTagData] = useState({ name: '', color: '#10b981' });
    const [isCreatingTag, setIsCreatingTag] = useState(false);

    // Dependency Management State
    const [dependencyModalTask, setDependencyModalTask] = useState(null);
    const [showDependencyManager, setShowDependencyManager] = useState(false);
    const [taskDependencies, setTaskDependencies] = useState({ predecessors: [], successors: [] });

    // Owner Transfer State
    const [showOwnerTransferModal, setShowOwnerTransferModal] = useState(false);
    
    // Deputy Owner State
    const [showDeputyModal, setShowDeputyModal] = useState(false);
    const [selectedDeputy, setSelectedDeputy] = useState('');
    
    // Delete Confirmation
    const [deleteConfirmTask, setDeleteConfirmTask] = useState(null);
    const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
    
    // Member Remove Confirmation
    const [memberToRemove, setMemberToRemove] = useState(null);

    const canManageTeamTasks = currentUserRole === 'admin' || currentUserRole === 'owner';

    // ==================== 依赖管理函数 ====================
    
    const loadDependencies = async (taskId) => {
        try {
            const deps = await getTeamTaskDependencies(teamId, taskId);
            setTaskDependencies(deps);
            return deps;
        } catch (err) {
            console.error('加载依赖失败:', err);
            return { predecessors: [], successors: [] };
        }
    };

    const handleAddDependency = async (taskId, dependsOnId) => {
        try {
            const checkResult = await checkTeamTaskCircularDependency(teamId, taskId, dependsOnId);
            if (checkResult.has_circular) {
                setPageNotice({ type: 'error', text: '添加此依赖会导致循环依赖！' });
                return false;
            }
            await addTeamTaskDependency(teamId, taskId, dependsOnId);
            setPageNotice({ type: 'success', text: '依赖关系添加成功' });
            await loadDependencies(taskId);
            return true;
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '添加依赖失败' });
            return false;
        }
    };

    const handleRemoveDependency = async (taskId, dependsOnId) => {
        try {
            await removeTeamTaskDependency(teamId, taskId, dependsOnId);
            setPageNotice({ type: 'success', text: '依赖关系已移除' });
            await loadDependencies(taskId);
            return true;
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '移除依赖失败' });
            return false;
        }
    };

    const handleManageDependencies = async (task) => {
        setDependencyModalTask(task);
        await loadDependencies(task.id);
        setShowDependencyManager(true);
    };

    // ==================== 副 Owner 管理 ====================
    
    const loadDeputyOwner = async () => {
        try {
            const res = await getDeputyOwner(teamId);
            setDeputyOwner(res.deputy_owner);
        } catch (err) {
            console.error('加载副 Owner 失败:', err);
        }
    };

    const handleSetDeputyOwner = async () => {
        if (!selectedDeputy) return;
        try {
            await setDeputyOwner(teamId, selectedDeputy);
            await loadDeputyOwner();
            setShowDeputyModal(false);
            setSelectedDeputy('');
            setPageNotice({ type: 'success', text: '副 Owner 设置成功' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '设置失败' });
        }
    };

    const handleRemoveDeputyOwner = async () => {
        if (!confirm('确定要移除副 Owner 吗？')) return;
        try {
            await removeDeputyOwner(teamId);
            await loadDeputyOwner();
            setPageNotice({ type: 'success', text: '副 Owner 已移除' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '移除失败' });
        }
    };

    // ==================== 成员管理 ====================
    
    const handleUpdateRole = async (memberId, newRole) => {
        if (currentUserRole !== 'owner') return;
        try {
            await updateMemberRole(teamId, memberId, { role: newRole });
            await refreshTeamData();
            setPageNotice({ type: 'success', text: `角色已更新为 ${newRole}` });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.message || err.message || "修改角色失败" });
        }
    };

    const handleRemoveMember = async (memberId, memberName) => {
        if (!confirm(`确定要将 ${memberName} 移出团队吗？\n该成员负责的未完成任务将自动退回公海池（负责人置空）。`)) {
            return;
        }
        try {
            const result = await removeTeamMember(teamId, memberId);
            setPageNotice({ 
                type: 'success', 
                text: `已移除成员，${result?.task_handling?.unassigned_count ?? 0} 个未完成任务已退回公海池`
            });
            await refreshTeamData();
            await fetchTeamTasks();
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '移除成员失败' });
        }
        setMemberToRemove(null);
    };

    const handleLeaveTeam = async () => {
        if (!confirm('确定要退出该团队吗？\n您负责的未完成任务将自动退回公海池（负责人置空）。已完成的任务保留原有记录。')) {
            return;
        }
        try {
            const result = await leaveTeam(teamId);
            setPageNotice({ type: 'success', text: '已退出团队' });
            navigate('/teams');
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '退出团队失败' });
        }
    };

    // ==================== Owner 离开处理 ====================
    
    const handleOwnerLeave = async (successorId = null) => {
        try {
            const result = await ownerLeaveWithTransfer(teamId, successorId);
            const taskCount = result?.task_handling?.unassigned_count ?? 0;
            if (result.is_frozen) {
                setPageNotice({ type: 'warning', text: result.message || '团队已冻结' });
            } else {
                setPageNotice({ type: 'success', text: `所有权已转让，您已离开团队。${taskCount > 0 ? `您的 ${taskCount} 个未完成任务已退回公海池。` : ''}` });
            }
            setTimeout(() => navigate('/teams'), 1500);
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '操作失败' });
        }
    };

    const handleDissolveTeam = async () => {
        if (!confirm(
            '⚠️ 警告：解散团队后，所有团队任务将转为个人任务，\n' +
            '并打上"解散团队任务"标签。此操作不可撤销！\n\n' +
            '确定要解散团队吗？'
        )) return;
        
        try {
            const result = await dissolveTeam(teamId);
            setPageNotice({ 
                type: 'success', 
                text: `团队已解散，${result.task_conversion?.count || 0} 个任务已转为个人任务` 
            });
            navigate('/teams');
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '解散团队失败' });
        }
    };

    const handleDeleteTeam = async () => {
        if (!confirm('确定要永久删除此团队吗？此操作将删除团队中的所有数据和成员，且不可恢复。')) return;
        try {
            await deleteTeam(teamId);
            navigate('/teams');
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.message || err.message || '删除团队失败' });
        }
    };

    // ==================== 数据获取 ====================
    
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
                const [teamDetailRes, tasksRes, userRes] = await Promise.all([
                    getTeamDetail(teamId),
                    getTeamTasks(teamId, {
                        page: currentPage,
                        size: pageSize,
                        ...queryConfig
                    }).catch(() => []),
                    getUserProfileApi().catch(() => null)
                ]);

                setCurrentUser(userRes);
                const detail = teamDetailRes?.team || teamDetailRes;
                setTeamData(detail);
                setMembers(detail?.members || []);
                const tasksData = tasksRes?.items || tasksRes?.tasks || (Array.isArray(tasksRes) ? tasksRes : []);
                setTasks(tasksData);
                setTotalPages(tasksRes?.pages || 1);
            } catch (err) {
                console.error("加载团队空间失败:", err);
                setError(err.data?.message || err.message || "无法加载团队数据");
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

    useEffect(() => {
        if (teamId && currentUserRole === 'owner') {
            loadDeputyOwner();
        }
    }, [teamId, currentUserRole]);

    useEffect(() => {
        return () => setPageNotice(null);
    }, [teamId]);

    useEffect(() => {
        setCurrentPage(1);
    }, [queryConfig]);

    // ==================== 任务操作 ====================
    
    const handleCreateTag = async (e) => {
        e.preventDefault();
        if (!newTagData.name.trim()) return;
        setIsCreatingTag(true);
        try {
            await createTeamTagApi(teamId, newTagData);
            setNewTagData({ name: '', color: '#10b981' });
            const tagsRes = await getTeamTaskTags(teamId);
            setTaskTags(tagsRes || []);
            setPageNotice({ type: 'success', text: '团队标签创建成功' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '创建标签失败' });
        } finally {
            setIsCreatingTag(false);
        }
    };

    const handleDeleteTag = async (tagId) => {
        if (!window.confirm('确定要删除此团队标签吗？相关任务将变为"无标签"。')) return;
        try {
            await deleteTeamTagApi(teamId, tagId);
            const tagsRes = await getTeamTaskTags(teamId);
            setTaskTags(tagsRes || []);
            setPageNotice({ type: 'success', text: '标签已删除' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '删除标签失败' });
        }
    };

    const handleAddMember = async (e) => {
        e.preventDefault();
        const username = newMemberUsername.trim();
        if (!username) return;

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
            setPageNotice({ type: 'success', text: '成员添加成功' });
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

        if (isCreateMode && !canManageTeamTasks) {
            setPageNotice({ type: 'error', text: '无权限：仅 Owner/Admin 可创建团队任务' });
            return;
        }

        if (isEditMode && !canManageTeamTasks && currentUserRole !== 'member') {
            setPageNotice({ type: 'error', text: '无权限：当前角色不可编辑团队任务' });
            return;
        }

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
                    taskToSubmit.id,
                    submitData,
                    currentUserRole === 'member' ? { member_scope: 'self_assigned' } : {}
                );
            }
            setTaskModalConfig(prev => ({ ...prev, isOpen: false }));
            await fetchTeamTasks();
            setPageNotice({ type: 'success', text: '任务保存成功' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.data?.message || err.message || '保存任务失败' });
        }
    };

    const handleTaskDelete = async (taskId, cascade = false) => {
        if (!canManageTeamTasks) {
            setPageNotice({ type: 'error', text: '无权限：仅 Owner/Admin 可删除团队任务' });
            return;
        }

        try {
            await deleteTeamTask(teamId, taskId, cascade);
            setTaskModalConfig(prev => ({ ...prev, isOpen: false }));
            await fetchTeamTasks();
            setPageNotice({ type: 'success', text: cascade ? '已级联删除依赖链上的所有任务' : '任务已删除' });
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.message || err.message || '删除任务失败' });
        }
    };

    // ==================== 渲染函数 ====================
    
    const renderPageNotice = () => {
        if (!pageNotice) return null;
        const base = 'rounded-lg p-3 mb-4 text-sm flex justify-between items-start';
        const styles = pageNotice.type === 'success'
            ? 'bg-emerald-50 text-emerald-700 border border-emerald-100'
            : pageNotice.type === 'info'
                ? 'bg-blue-50 text-blue-700 border border-blue-100'
                : pageNotice.type === 'warning'
                    ? 'bg-orange-50 text-orange-700 border border-orange-100'
                    : 'bg-red-50 text-red-700 border border-red-100';
        return (
            <div className={`${base} ${styles}`}>
                <div className="flex-1">{pageNotice.text}</div>
                <button onClick={() => setPageNotice(null)} className="ml-4 text-gray-500 hover:text-gray-700">✕</button>
            </div>
        );
    };

    const renderMembersTab = () => (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">团队成员</h3>
                    <p className="text-sm text-gray-500 mt-1">管理团队内的所有人员与权限分配</p>
                </div>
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

            {/* 副 Owner 信息栏 */}
            {deputyOwner && currentUserRole === 'owner' && (
                <div className="mb-4 p-3 bg-amber-50 rounded-xl border border-amber-200 flex justify-between items-center">
                    <div className="flex items-center gap-2">
                        <Star size={16} className="text-amber-600" />
                        <span className="text-sm text-amber-700">
                            副 Owner：<span className="font-bold">{deputyOwner.nickname || deputyOwner.username}</span>
                        </span>
                    </div>
                    <button
                        onClick={handleRemoveDeputyOwner}
                        className="text-xs text-red-500 hover:text-red-600 flex items-center gap-1"
                    >
                        <X size={12} />
                        移除
                    </button>
                </div>
            )}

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
                                            <div className="flex items-center gap-2">
                                                <div className="text-sm font-bold text-gray-800">{member.nickname || member.username}</div>
                                                {deputyOwner?.id === member.id && (
                                                    <span className="text-[10px] px-1.5 py-0.5 bg-amber-100 text-amber-700 rounded-full flex items-center gap-0.5">
                                                        <Star size={10} /> 副 Owner
                                                    </span>
                                                )}
                                            </div>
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
                                                {/* 副 Owner 设置按钮 */}
                                                <button
                                                    onClick={() => {
                                                        setSelectedDeputy(member.id);
                                                        setShowDeputyModal(true);
                                                    }}
                                                    className={`p-1.5 rounded-md transition-colors ${
                                                        deputyOwner?.id === member.id
                                                            ? 'text-amber-600 bg-amber-50'
                                                            : 'text-gray-400 hover:text-amber-600 hover:bg-amber-50'
                                                    }`}
                                                    title={deputyOwner?.id === member.id ? '当前副 Owner' : '设为副 Owner'}
                                                >
                                                    <Star size={14} />
                                                </button>
                                                
                                                {/* 角色升降级 */}
                                                {member.role?.toLowerCase() === 'admin' ? (
                                                    <button
                                                        onClick={() => handleUpdateRole(member.id, 'member')}
                                                        className="flex items-center text-orange-500 hover:bg-orange-50 px-2 py-1 rounded-md transition-colors"
                                                        title="降级为普通成员"
                                                    >
                                                        <ArrowDownCircle size={16} className="mr-1" />
                                                        设为成员
                                                    </button>
                                                ) : member.role?.toLowerCase() === 'member' ? (
                                                    <button
                                                        onClick={() => handleUpdateRole(member.id, 'admin')}
                                                        className="flex items-center text-blue-600 hover:bg-blue-50 px-2 py-1 rounded-md transition-colors"
                                                        title="提升为管理员"
                                                    >
                                                        <ArrowUpCircle size={16} className="mr-1" />
                                                        设为管理
                                                    </button>
                                                ) : null}
                                                
                                                {/* 移除成员按钮 */}
                                                <button
                                                    onClick={() => setMemberToRemove(member)}
                                                    className="flex items-center text-red-500 hover:bg-red-50 px-2 py-1 rounded-md transition-colors"
                                                    title="移出团队"
                                                >
                                                    <X size={16} className="mr-1" />
                                                    移出
                                                </button>
                                            </div>
                                        ) : (
                                            <span className="text-gray-400 text-xs italic">— 本人 —</span>
                                        )
                                    ) : currentUserRole !== 'owner' && member.id === currentUser?.id ? (
                                        <button
                                            onClick={handleLeaveTeam}
                                            className="flex items-center text-red-500 hover:bg-red-50 px-2 py-1 rounded-md transition-colors"
                                        >
                                            <LogOut size={16} className="mr-1" />
                                            退出团队
                                        </button>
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

    const renderTasksTab = () => (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6 min-h-[400px]">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">团队任务看板</h3>
                    <p className="text-sm text-gray-500 mt-1">查看与管理团队内的共享流转任务</p>
                </div>
                <div className="flex gap-2">
                    {currentUserRole === 'owner' && (
                        <button
                            onClick={() => setIsManagingTags(true)}
                            className="flex items-center px-4 py-2 bg-white text-emerald-600 border border-emerald-600 rounded-lg font-bold hover:bg-emerald-50 transition-colors shadow-sm"
                        >
                            <Tag size={18} className="mr-1" />
                            管理标签
                        </button>
                    )}
                    {(currentUserRole === 'admin' || currentUserRole === 'owner') && (
                        <button
                            onClick={() => {
                                setTaskModalConfig({
                                    isOpen: true,
                                    mode: 'create',
                                    taskData: { title: '', description: '', status: 'pending', priority: 'medium', deadline: '', tag_id: null }
                                });
                            }}
                            className="flex items-center px-4 py-2 bg-emerald-600 text-white rounded-lg font-bold hover:bg-emerald-700 transition-colors shadow-sm"
                        >
                            <Plus size={18} className="mr-1" />
                            创建任务
                        </button>
                    )}
                </div>
            </div>

            {/* 过滤与排序 */}
            <div className="mb-6 space-y-4">
                <div className="flex items-center space-x-2 overflow-x-auto pb-2">
                    <button
                        onClick={() => setQueryConfig({ ...queryConfig, tag_id: null })}
                        className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all ${queryConfig.tag_id === null ? 'bg-emerald-600 text-white shadow-md' : 'bg-white text-gray-600 border hover:bg-gray-50'}`}
                    >
                        全部
                    </button>
                    <button
                        onClick={() => setQueryConfig({ ...queryConfig, tag_id: 0 })}
                        className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all ${queryConfig.tag_id === 0 ? 'bg-gray-800 text-white shadow-md' : 'bg-white text-gray-600 border hover:bg-gray-50'}`}
                    >
                        无标签
                    </button>
                    {taskTags.map(tag => (
                        <button
                            key={tag.id}
                            onClick={() => setQueryConfig({ ...queryConfig, tag_id: tag.id })}
                            className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all border ${queryConfig.tag_id === tag.id ? 'shadow-md scale-105' : 'opacity-70 hover:opacity-100'}`}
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
                                setTaskDependencies({ predecessors: [], successors: [] });
                                const canMemberEditThisTask =
                                    currentUserRole === 'member' &&
                                    String(task.assignee_id) === String(currentUser?.id);
                                setTaskModalConfig({
                                    isOpen: true,
                                    mode: (canManageTeamTasks || canMemberEditThisTask) ? 'edit' : 'view',
                                    taskData: { ...task }
                                });
                            }}
                            isManagementMode={false}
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
                            onDeleteClick={() => {
                                setDeleteConfirmTask(task);
                                setShowDeleteConfirm(true);
                            }}
                            onManageDependencies={() => handleManageDependencies(task)}
                            canManageDependencies={canManageTeamTasks}
                            showDependencyBadge={true}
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

                        <div className="flex items-center justify-between">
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
                            
                            {/* Owner 操作按钮组 */}
                            {currentUserRole === 'owner' && (
                                <div className="flex items-center gap-2">
                                    <button
                                        onClick={() => setShowOwnerTransferModal(true)}
                                        className="flex items-center gap-1 px-3 py-1.5 text-sm bg-blue-50 text-blue-600 hover:bg-blue-100 rounded-lg transition-colors"
                                        title="转让团队或离开"
                                    >
                                        <Crown size={14} />
                                        转让/离开
                                    </button>
                                    <button
                                        onClick={handleDissolveTeam}
                                        className="flex items-center gap-1 px-3 py-1.5 text-sm bg-orange-50 text-orange-600 hover:bg-orange-100 rounded-lg transition-colors"
                                        title="解散团队"
                                    >
                                        <AlertTriangle size={14} />
                                        解散团队
                                    </button>
                                    <button
                                        onClick={handleDeleteTeam}
                                        className="flex items-center gap-1 px-3 py-1.5 text-sm bg-red-50 text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                                        title="永久删除团队"
                                    >
                                        <Trash2 size={14} />
                                        删除团队
                                    </button>
                                </div>
                            )}
                        </div>
                    </div>

                    {/* 页面提示区 */}
                    {renderPageNotice()}

                    {/* Tab 导航部分 */}
                    <div className="flex space-x-2 mb-6 border-b border-gray-200">
                        <button
                            onClick={() => setActiveTab('tasks')}
                            className={`px-6 py-3 font-bold text-sm tracking-wide border-b-2 transition-all ${activeTab === 'tasks'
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
                            className={`px-6 py-3 font-bold text-sm tracking-wide border-b-2 transition-all ${activeTab === 'members'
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

            {/* 设置副 Owner 弹窗 */}
            {showDeputyModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-gray-900/50 backdrop-blur-sm">
                    <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl">
                        <div className="flex justify-between items-center mb-4">
                            <h3 className="text-xl font-bold text-gray-800 flex items-center gap-2">
                                <Star size={20} className="text-amber-600" />
                                设置副 Owner
                            </h3>
                            <button onClick={() => setShowDeputyModal(false)} className="text-gray-400 hover:text-gray-600">
                                <X size={20} />
                            </button>
                        </div>
                        <p className="text-sm text-gray-600 mb-4">
                            副 Owner 将在您离开团队时自动成为新 Owner。建议选择值得信赖的成员担任。
                        </p>
                        <div className="mb-4">
                            <select
                                value={selectedDeputy}
                                onChange={(e) => setSelectedDeputy(e.target.value)}
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-amber-500 outline-none"
                            >
                                <option value="">请选择副 Owner</option>
                                {members
                                    .filter(m => m.id !== currentUser?.id && m.role !== 'owner')
                                    .map(m => (
                                        <option key={m.id} value={m.id}>
                                            {m.nickname || m.username} ({m.role === 'admin' ? 'Admin' : 'Member'})
                                            {deputyOwner?.id === m.id && ' - 当前副 Owner'}
                                        </option>
                                    ))}
                            </select>
                        </div>
                        <div className="flex justify-end gap-3">
                            <button
                                onClick={() => setShowDeputyModal(false)}
                                className="px-4 py-2 bg-gray-100 rounded-lg hover:bg-gray-200"
                            >
                                取消
                            </button>
                            <button
                                onClick={handleSetDeputyOwner}
                                disabled={!selectedDeputy}
                                className="px-4 py-2 bg-amber-600 text-white rounded-lg hover:bg-amber-700 disabled:bg-gray-300"
                            >
                                确认设置
                            </button>
                        </div>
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
                onDelete={() => handleTaskDelete(taskModalConfig.taskData?.id, false)}
                allTags={taskTags}
                isTeamTask={true}
                teamMembers={members}
                currentUserRole={currentUserRole}
                currentUserId={currentUser?.id}
                dependencies={taskDependencies}
                onManageDependencies={() => {
                    if (taskModalConfig.taskData) {
                        handleManageDependencies(taskModalConfig.taskData);
                    }
                }}
                canManageDependencies={canManageTeamTasks}
            />

            {/* 依赖管理弹窗 */}
            {showDependencyManager && dependencyModalTask && (
                <DependencyManager
                    isOpen={showDependencyManager}
                    onClose={() => setShowDependencyManager(false)}
                    taskId={dependencyModalTask.id}
                    taskTitle={dependencyModalTask.title}
                    onAddDependency={(depId) => handleAddDependency(dependencyModalTask.id, depId)}
                    onRemoveDependency={(depId) => handleRemoveDependency(dependencyModalTask.id, depId)}
                    loadDependencies={() => loadDependencies(dependencyModalTask.id)}
                    isTeamTask={true}
                    teamId={teamId}
                    currentUserId={currentUser?.id}
                    canManage={canManageTeamTasks}
                    availableTasks={tasks.filter(t => t.id !== dependencyModalTask.id).map(t => ({
                        id: t.id,
                        title: t.title,
                        status: t.status,
                        deadline: t.deadline
                    }))}
                />
            )}

            {/* Owner 转让/离开弹窗 */}
            {showOwnerTransferModal && (
                <OwnerTransferModal
                    isOpen={showOwnerTransferModal}
                    onClose={() => setShowOwnerTransferModal(false)}
                    members={members}
                    deputyOwnerId={deputyOwner?.id}
                    onTransfer={(successorId) => handleOwnerLeave(successorId)}
                    onLeaveWithoutSuccessor={() => handleOwnerLeave(null)}
                    currentUserName={currentUser?.username}
                    currentUserId={currentUser?.id}
                    teamName={teamData?.name}
                />
            )}

            {/* 级联删除确认弹窗 */}
            {showDeleteConfirm && deleteConfirmTask && (
                <TaskDeleteConfirm
                    isOpen={showDeleteConfirm}
                    onClose={() => setShowDeleteConfirm(false)}
                    task={deleteConfirmTask}
                    onDelete={(cascade) => {
                        setShowDeleteConfirm(false);
                        handleTaskDelete(deleteConfirmTask.id, cascade);
                    }}
                />
            )}

            {/* 成员移除确认弹窗 */}
            {memberToRemove && (
                <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
                    <div className="bg-white rounded-2xl p-6 max-w-md w-full">
                        <h3 className="text-xl font-bold mb-4">确认移出成员</h3>
                        <p className="text-gray-600 mb-2">
                            确定要将 <span className="font-bold">{memberToRemove.nickname || memberToRemove.username}</span> 移出团队吗？
                        </p>
                        <p className="text-sm text-amber-600 bg-amber-50 p-2 rounded-lg mb-4">
                            ⚠️ 该成员负责的未完成任务将自动退回公海池（负责人置空），已完成任务保留负责人记录。
                        </p>
                        <div className="flex justify-end gap-3">
                            <button onClick={() => setMemberToRemove(null)} className="px-4 py-2 bg-gray-100 rounded-lg">取消</button>
                            <button onClick={() => handleRemoveMember(memberToRemove.id, memberToRemove.username)} className="px-4 py-2 bg-red-500 text-white rounded-lg">确认移出</button>
                        </div>
                    </div>
                </div>
            )}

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