import React, { useState, useEffect } from 'react';
import {
    ClipboardList, ChevronDown,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { getTasksApi, createTaskApi, updateTaskApi, deleteTaskApi, getTaskDependenciesApi, addTaskDependencyApi, removeTaskDependencyApi, checkCircularDependencyApi } from '../api/tasks';
import { getAssignedTeamTasksApi } from '../api/teams';
import { getTagsApi } from '../api/tags';
import { fetchMeApi } from '../api/auth';
import { PAGE_CONFIG } from '../api/const';
import { getUserProfileApi } from '../api/users';
import StatusModal from '../components/StatusModal';
import TaskHeader from '../components/TaskHeader';
import TaskModal from '../components/TaskModal';
import TaskCard from '../components/TaskCard';
import PageTransition from '../components/PageTransition';
import DependencyManager from '../components/DependencyManager';
import TaskDeleteConfirm from '../components/TaskDeleteConfirm';

const TasksPage = () => {
    const [userInfo, setUserInfo] = useState(null);
    const [isVerifying, setIsVerifying] = useState(true);

    const [taskList, setTaskList] = useState([]);
    const [tags, setTags] = useState([]);
    const [currentPage, setCurrentPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [isLoading, setIsLoading] = useState(false);
    const [isManagementMode, setIsManagementMode] = useState(false);
    const [selectedIds, setSelectedIds] = useState([]);
    const [isUserMenuOpen, setIsUserMenuOpen] = useState(false);
    const [showDeleteSuccess, setShowDeleteSuccess] = useState(false);
    const [deleteConfirmVisible, setDeleteConfirmVisible] = useState(false);
    const [pendingDeleteConfig, setPendingDeleteConfig] = useState({ type: null, id: null, cascade: false });
    const [pageNotice, setPageNotice] = useState(null);
    const [modalConfig, setModalConfig] = useState({
        isOpen: false,
        mode: 'view',
        taskData: null
    });

    // 依赖管理相关状态
    const [dependencyModalTask, setDependencyModalTask] = useState(null);
    const [showDependencyManager, setShowDependencyManager] = useState(false);
    const [taskDependencies, setTaskDependencies] = useState({ predecessors: [], successors: [] });
    const [deleteConfirmTask, setDeleteConfirmTask] = useState(null);
    const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

    const [queryConfig, setQueryConfig] = useState({
        tag_id: null,
        sort_by: 'created_at',
        order: 'desc',
    });
    const [direction, setDirection] = useState(1);
    const [pageSize, setPageSize] = useState(PAGE_CONFIG.PAGE_SIZE);

    const userStr = localStorage.getItem('user');
    const userData = userStr ? JSON.parse(userStr) : null;
    const username = userData?.username || '用户';
    const [userProfile, setUserProfile] = useState(null);
    const navigate = useNavigate();

    // 登出逻辑
    const handleLogout = () => {
        localStorage.clear();
        navigate('/login');
    };

    // ==================== 依赖管理函数 ====================
    
    const loadDependencies = async (taskId) => {
        try {
            const deps = await getTaskDependenciesApi(taskId);
            setTaskDependencies(deps);
            return deps;
        } catch (err) {
            console.error('加载依赖失败:', err);
            return { predecessors: [], successors: [] };
        }
    };

    const handleAddDependency = async (taskId, dependsOnId) => {
        try {
            const checkResult = await checkCircularDependencyApi(taskId, dependsOnId);
            if (checkResult.has_circular) {
                setPageNotice({ type: 'error', text: '添加此依赖会导致循环依赖！' });
                return false;
            }
            await addTaskDependencyApi(taskId, dependsOnId);
            await loadDependencies(taskId);
            return true;
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '添加依赖失败' });
            return false;
        }
    };

    const handleRemoveDependency = async (taskId, dependsOnId) => {
        try {
            await removeTaskDependencyApi(taskId, dependsOnId);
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

    // 获取可用的个人任务列表
    const getAvailablePersonalTasks = () => {
        if (!dependencyModalTask) return [];
        return taskList
            .filter(t => 
                t.sourceType !== 'team' && 
                t.id !== dependencyModalTask.id
            )
            .map(t => ({
                id: t.id,
                title: t.title,
                status: t.status,
                deadline: t.deadline
            }));
    };

    // ==================== 数据请求 ====================
    
    const fetchTasks = async () => {
        setIsLoading(true);
        try {
            const personalParams = {
                ...queryConfig,
            };
            delete personalParams.tag_id;

            const firstPersonalRes = await getTasksApi({ ...personalParams, page: 1, size: 200 });
            let personalRaw = firstPersonalRes?.items || (Array.isArray(firstPersonalRes) ? firstPersonalRes : []);
            const totalPersonalPages = firstPersonalRes?.pages || 1;

            if (firstPersonalRes?.items && totalPersonalPages > 1) {
                const restPageRequests = [];
                for (let page = 2; page <= totalPersonalPages; page++) {
                    restPageRequests.push(getTasksApi({ ...personalParams, page, size: 200 }));
                }
                const restPages = await Promise.all(restPageRequests);
                const restItems = restPages.flatMap(res => res?.items || []);
                personalRaw = [...personalRaw, ...restItems];
            }

            const personalTasks = personalRaw.map(task => ({
                ...task,
                sourceType: 'personal',
                sourceLabel: '个人'
            }));

            const teamAssignedRes = await getAssignedTeamTasksApi({
                sort_by: queryConfig.sort_by,
                order: queryConfig.order
            }).catch(() => []);
            const teamAssignedRaw = teamAssignedRes?.items || (Array.isArray(teamAssignedRes) ? teamAssignedRes : []);
            const teamAssignedTasks = teamAssignedRaw.map(task => ({
                ...task,
                sourceType: 'team',
                sourceLabel: task.team_name ? `团队:${task.team_name}` : '团队任务'
            }));

            let mergedTasks = [...personalTasks, ...teamAssignedTasks];
            if (queryConfig.tag_id !== null) {
                if (queryConfig.tag_id === 0) {
                    mergedTasks = mergedTasks.filter(task => !task.tag_id);
                } else {
                    mergedTasks = mergedTasks.filter(task => task.tag_id === queryConfig.tag_id);
                }
            }

            const getSortWeight = (task) => {
                if (queryConfig.sort_by === 'priority') {
                    return { high: 3, medium: 2, low: 1 }[task.priority] || 0;
                }
                if (queryConfig.sort_by === 'status') {
                    return { in_progress: 3, pending: 2, done: 1 }[task.status] || 0;
                }
                if (queryConfig.sort_by === 'deadline') {
                    return task.deadline ? new Date(task.deadline).getTime() : null;
                }
                return task.created_at ? new Date(task.created_at).getTime() : 0;
            };

            mergedTasks.sort((a, b) => {
                const aVal = getSortWeight(a);
                const bVal = getSortWeight(b);
                if (aVal === null && bVal === null) return 0;
                if (aVal === null) return 1;
                if (bVal === null) return -1;
                return queryConfig.order === 'asc' ? aVal - bVal : bVal - aVal;
            });

            const pages = Math.max(1, Math.ceil(mergedTasks.length / pageSize));
            const safePage = Math.min(currentPage, pages);
            const start = (safePage - 1) * pageSize;
            const pagedTasks = mergedTasks.slice(start, start + pageSize);

            if (safePage !== currentPage) {
                setCurrentPage(safePage);
            }
            setTaskList(pagedTasks);
            setTotalPages(pages);
        } catch (err) {
            console.error("加载失败", err);
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        setCurrentPage(1);
    }, [queryConfig]);

    useEffect(() => {
        fetchTasks();
    }, [currentPage, pageSize, queryConfig]);

    useEffect(() => {
        const initProfile = async () => {
            try {
                const profile = await getUserProfileApi();
                setUserProfile(profile);
            } catch (err) {
                console.error("加载用户信息失败", err);
            }
        };
        initProfile();
    }, []);

    useEffect(() => {
        const calculatePageSize = () => {
            const width = window.innerWidth;
            const height = window.innerHeight;

            let cols = 1;
            if (width >= 768) cols = 2;
            if (width >= 1024) cols = 3;

            const availableHeight = height - 200;
            const rowHeight = width < 768 ? 140 : 200;
            const rows = Math.max(1, Math.floor(availableHeight / rowHeight));

            const newSize = rows * cols;
            setPageSize(prev => prev !== newSize ? newSize : prev);
        };

        calculatePageSize();
        window.addEventListener('resize', calculatePageSize);
        return () => window.removeEventListener('resize', calculatePageSize);
    }, []);

    useEffect(() => {
        const initSession = async () => {
            const userStr = localStorage.getItem('user');

            if (!userStr) {
                navigate('/login');
                return;
            }

            try {
                const res = await fetchMeApi();
                setUserInfo(res);
                const tagsRes = await getTagsApi();
                console.log("Fetched Tags:", tagsRes);
                setTags(tagsRes || []);
            } catch (error) {
                console.error("身份验证失败:", error);
                navigate('/login');
            }
        };

        initSession();
    }, []);

    // ==================== 任务操作 ====================
    
    const handleSubmit = async () => {
        const taskToSubmit = modalConfig.taskData;

        if (!taskToSubmit || !taskToSubmit.title.trim()) return;

        const submitData = {
            ...taskToSubmit,
            deadline: taskToSubmit.deadline ? `${taskToSubmit.deadline}:00` : null
        };

        try {
            await createTaskApi(submitData);
            setModalConfig(prev => ({ ...prev, isOpen: false }));
            await fetchTasks();
        } catch (err) {
            setPageNotice({ type: 'error', text: err.data?.error || '创建任务失败，请检查网络' });
        }
    };

    const handleCardClick = (task) => {
        setTaskDependencies({ predecessors: [], successors: [] });
        setModalConfig({
            isOpen: true,
            mode: isManagementMode ? 'edit' : 'view',
            taskData: { ...task }
        });
    };

    const onClickDelete = (id) => {
        setPendingDeleteConfig({ type: 'single', id, cascade: false });
        setDeleteConfirmVisible(true);
    };

    const onClickBatchDelete = () => {
        if (selectedIds.length === 0) return;
        setPendingDeleteConfig({ type: 'batch', id: null, cascade: false });
        setDeleteConfirmVisible(true);
    };

    const executeDelete = async (cascade = false) => {
        const { type, id } = pendingDeleteConfig;
        setDeleteConfirmVisible(false);

        try {
            if (type === 'single') {
                await deleteTaskApi(id, cascade);
                await fetchTasks();
                setModalConfig(prev => ({ ...prev, isOpen: false }));
            } else if (type === 'batch') {
                await Promise.all(selectedIds.map(id => deleteTaskApi(id, false)));
                await fetchTasks();
                setSelectedIds([]);
                setIsManagementMode(false);
                setShowDeleteSuccess(true);
            }
        } catch (err) {
            console.error("删除失败", err);
            setPageNotice({ type: 'error', text: err.data?.error || err.message || '删除失败' });
        }
    };

    const handleUpdateSave = async () => {
        const selectedTask = modalConfig.taskData;
        if (!selectedTask.title || selectedTask.title.trim().length === 0) {
            setPageNotice({ type: 'error', text: "任务标题不能为空！" });
            return;
        }

        try {
            const submitData = {
                ...selectedTask,
                deadline: selectedTask.deadline ? selectedTask.deadline.replace(' ', 'T') : null
            };
            const updated = await updateTaskApi(selectedTask.id, submitData);
            setTaskList(prev => prev.map(t => t.id === updated.id ? updated : t));
            setModalConfig(prev => ({ ...prev, isOpen: false }));
        } catch (err) {
            setPageNotice({ type: 'error', text: "保存失败：" + (err.data?.error || "服务器错误") });
        }
    };

    const goToNextPage = () => {
        if (currentPage < totalPages) {
            setDirection(1);
            setCurrentPage(prev => prev + 1);
        }
    };

    const goToPrevPage = () => {
        if (currentPage > 1) {
            setDirection(-1);
            setCurrentPage(prev => prev - 1);
        }
    };

    const renderPageNotice = () => {
        if (!pageNotice) return null;
        const styles = pageNotice.type === 'error'
            ? 'bg-red-50 text-red-700 border border-red-100'
            : 'bg-emerald-50 text-emerald-700 border border-emerald-100';
        return (
            <div className={`rounded-lg p-3 mb-4 text-sm flex justify-between items-start ${styles}`}>
                <span className="flex-1">{pageNotice.text}</span>
                <button onClick={() => setPageNotice(null)} className="ml-4 text-gray-500 hover:text-gray-700">&times;</button>
            </div>
        );
    };

    return (
        <div className="min-h-screen bg-gray-50 p-6">
            <TaskHeader
                username={userProfile?.nickname || userProfile?.username || '加载中...'}
                avatarUrl={userProfile?.avatar_url}
                isManagementMode={isManagementMode}
                setIsManagementMode={setIsManagementMode}
                setSelectedIds={setSelectedIds}
                setModalConfig={setModalConfig}
                isUserMenuOpen={isUserMenuOpen}
                setIsUserMenuOpen={setIsUserMenuOpen}
                handleLogout={handleLogout}
            />

            {renderPageNotice()}

            <div className="mb-6 space-y-4">
                <div className="flex items-center space-x-2 overflow-x-auto pb-2 scrollbar-hide">
                    <button
                        onClick={() => setQueryConfig({ ...queryConfig, tag_id: null })}
                        className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all
                ${queryConfig.tag_id === null ? 'bg-blue-600 text-white shadow-md' : 'bg-white text-gray-600 border hover:bg-gray-50'}`}
                    >
                        全部
                    </button>

                    <button
                        onClick={() => setQueryConfig({ ...queryConfig, tag_id: 0 })}
                        className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all
                ${queryConfig.tag_id === 0 ? 'bg-gray-800 text-white shadow-md' : 'bg-white text-gray-600 border hover:bg-gray-50'}`}
                    >
                        无标签
                    </button>

                    {tags.map(tag => (
                        <button
                            key={tag.id}
                            onClick={() => setQueryConfig({ ...queryConfig, tag_id: tag.id })}
                            className={`px-4 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all border
                    ${queryConfig.tag_id === tag.id ? 'shadow-md scale-105' : 'opacity-70 hover:opacity-100'}`}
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

                <div className="flex items-center justify-between bg-white p-2 rounded-xl border border-gray-100 shadow-sm">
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
                        className="flex items-center space-x-1 px-3 py-1 hover:bg-gray-50 rounded-lg transition-colors text-blue-600 font-bold text-xs"
                    >
                        <span>{queryConfig.order === 'desc' ? '降序' : '升序'}</span>
                        <ChevronDown size={14} className={`transition-transform ${queryConfig.order === 'asc' ? 'rotate-180' : ''}`} />
                    </button>
                </div>
            </div>

            <PageTransition pageKey={currentPage} direction={direction}>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {taskList.length > 0 ? (
                        taskList.map(task => (
                            <TaskCard
                                key={`${task.sourceType || 'personal'}-${task.id}`}
                                task={task}
                                isManagementMode={isManagementMode && task.sourceType !== 'team'}
                                isSelected={task.sourceType !== 'team' && selectedIds.includes(task.id)}
                                isLoading={isLoading}
                                onCardClick={(selectedTask) => {
                                    if (selectedTask.sourceType === 'team') {
                                        setModalConfig({ isOpen: true, mode: 'view', taskData: { ...selectedTask } });
                                        return;
                                    }
                                    handleCardClick(selectedTask);
                                }}
                                hideActions={task.sourceType === 'team'}
                                onSelectChange={(id) => {
                                    if (task.sourceType === 'team') return;
                                    setSelectedIds(prev =>
                                        prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
                                    );
                                }}
                                onEditClick={(taskItem) => {
                                    if (taskItem.sourceType === 'team') {
                                        setPageNotice({ type: 'error', text: '团队分配任务请在对应团队空间内操作' });
                                        return;
                                    }
                                    setModalConfig({ isOpen: true, mode: 'edit', taskData: { ...taskItem } });
                                }}
                                onDeleteClick={() => {
                                    if (task.sourceType === 'team') {
                                        setPageNotice({ type: 'error', text: '团队分配任务请在对应团队空间内操作' });
                                        return;
                                    }
                                    setDeleteConfirmTask(task);
                                    setShowDeleteConfirm(true);
                                }}
                                onManageDependencies={() => handleManageDependencies(task)}
                                canManageDependencies={task.sourceType !== 'team'}
                                showDependencyBadge={true}
                            />
                        ))
                    ) : (
                        <div className="col-span-full flex flex-col items-center justify-center py-20 bg-white/50 rounded-3xl border-2 border-dashed border-gray-200">
                            <div className="bg-gray-100 p-6 rounded-full mb-4">
                                <ClipboardList size={48} className="text-gray-400" />
                            </div>
                            <h3 className="text-xl font-bold text-gray-700">暂无任务</h3>
                            <p className="text-gray-400 mt-2 mb-6 text-center max-w-xs">
                                你的清单目前空空如也，点击右上角的"+"号开启高效的一天吧！
                            </p>
                            <button
                                onClick={() => setModalConfig({
                                    isOpen: true,
                                    mode: 'create',
                                    taskData: { title: '', description: '', status: 'pending', priority: 'medium', deadline: '', tag_id: null }
                                })}
                                className="px-6 py-2 bg-blue-600 text-white rounded-lg font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-100"
                            >
                                立即创建
                            </button>
                        </div>
                    )}
                </div>
            </PageTransition>

            <div className="sticky bottom-6 mt-12 bg-white/80 backdrop-blur-md p-4 rounded-2xl border border-gray-100 shadow-xl flex flex-col md:flex-row items-center justify-between gap-4">
                <div className="flex items-center space-x-3">
                    {isManagementMode ? (
                        <>
                            <span className="text-sm text-gray-500 mr-2">已选 {selectedIds.length} 项</span>
                            <button
                                onClick={() => setSelectedIds([])}
                                className="px-4 py-2 text-sm font-medium text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                            >
                                取消选择
                            </button>
                            <button
                                disabled={selectedIds.length === 0}
                                onClick={onClickBatchDelete}
                                className="px-6 py-2 bg-red-500 hover:bg-red-600 disabled:bg-gray-300 text-white rounded-lg font-bold shadow-lg shadow-red-100 transition-all"
                            >
                                批量删除
                            </button>
                        </>
                    ) : (
                        <div className="text-sm text-gray-400 italic">点击卡片查看详情，点击上方设置图标开启管理</div>
                    )}
                </div>

                <div className="flex items-center space-x-4">
                    <button
                        disabled={currentPage === 1 || isLoading}
                        onClick={goToPrevPage}
                        className="p-2 border rounded-lg hover:bg-gray-50 disabled:opacity-30"
                    >
                        上一页
                    </button>
                    <span className="text-sm font-bold text-gray-700">{currentPage} / {totalPages}</span>
                    <button
                        disabled={currentPage === totalPages || isLoading}
                        onClick={goToNextPage}
                        className="p-2 border rounded-lg hover:bg-gray-50 disabled:opacity-30"
                    >
                        下一页
                    </button>
                </div>
            </div>

            {/* 任务模态框 */}
            <TaskModal
                isOpen={modalConfig.isOpen}
                mode={modalConfig.mode}
                task={modalConfig.taskData}
                allTags={tags}
                setTask={(data) => setModalConfig({ ...modalConfig, taskData: data })}
                onClose={() => setModalConfig({ ...modalConfig, isOpen: false })}
                onEdit={() => setModalConfig({ ...modalConfig, mode: 'edit' })}
                onSave={modalConfig.mode === 'create' ? handleSubmit : handleUpdateSave}
                onDelete={() => {
                    if (modalConfig.taskData?.id) {
                        setDeleteConfirmTask(modalConfig.taskData);
                        setShowDeleteConfirm(true);
                        setModalConfig({ ...modalConfig, isOpen: false });
                    }
                }}
                dependencies={taskDependencies}
                onManageDependencies={() => {
                    if (modalConfig.taskData) {
                        handleManageDependencies(modalConfig.taskData);
                    }
                }}
                canManageDependencies={modalConfig.taskData?.sourceType !== 'team'}
            />

            {/* 批量删除成功提示 */}
            <StatusModal
                isOpen={showDeleteSuccess}
                onClose={() => setShowDeleteSuccess(false)}
                title="删除成功"
                content="所选的任务已从您的列表中彻底移除。"
                type="success"
                buttonText="OK"
            />

            {/* 普通删除确认弹窗 */}
            <StatusModal
                isOpen={deleteConfirmVisible}
                title={pendingDeleteConfig.type === 'batch' ? '确认批量删除？' : '确认删除任务？'}
                content={pendingDeleteConfig.type === 'batch'
                    ? `确定要永久删除这 ${selectedIds.length} 项任务吗？`
                    : "确定要删除这个任务吗？"
                }
                type="danger"
                showCancel={true}
                cancelText="取消"
                buttonText="确定删除"
                onClose={() => setDeleteConfirmVisible(false)}
                onConfirm={() => executeDelete(false)}
            />

            {/* 级联删除确认弹窗 */}
            {showDeleteConfirm && deleteConfirmTask && (
                <TaskDeleteConfirm
                    isOpen={showDeleteConfirm}
                    onClose={() => setShowDeleteConfirm(false)}
                    task={deleteConfirmTask}
                    onDelete={(cascade) => {
                        setShowDeleteConfirm(false);
                        setPendingDeleteConfig({ type: 'single', id: deleteConfirmTask.id, cascade });
                        executeDelete(cascade);
                    }}
                />
            )}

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
                    isTeamTask={false}
                    currentUserId={userInfo?.id}
                    canManage={true}
                    availableTasks={getAvailablePersonalTasks()}
                />
            )}
        </div>
    );
};

export default TasksPage;