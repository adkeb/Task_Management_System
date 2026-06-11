import React, { useEffect, useState } from 'react';
import { X, Edit2 } from 'lucide-react';
import { formatFullTime } from '../utils/time';
import featureFlags from '../constants/featureFlags';
import { HTTP_STATUS } from '../api/const';
import { getTaskLogsApi } from '../api/tasks';
import { getTeamTaskLogsApi } from '../api/teams';
import TaskDependencySummary from './task-modal/TaskDependencySummary';
import TaskFieldEditor from './task-modal/TaskFieldEditor';
import TaskLogTimeline from './task-modal/TaskLogTimeline';

const TaskModal = ({
    isOpen,
    onClose,
    mode, // 'create', 'view', 'edit'
    task, // 当前正在编辑/查看的任务数据
    setTask, // 用于修改任务数据的回调
    onSave, // 保存/创建的回调
    onDelete, // 删除回调
    onEdit, // 切换到编辑模式的回调
    allTags = [], // 接收标签列表
    isTeamTask = false, // 标记该控制模态框是否在团队上下文中
    teamMembers = [], // 供指派的团队成员
    currentUserRole = 'member', // 当前用户的权限（用于判断是否允许分配）
    currentUserId = null, // 当前用户的 id（用于判断 member 是否为任务受让人）
    dependencies = null,           
    onManageDependencies,          
    canManageDependencies = false,
    teamCode = null
}) => {
    const isView = mode === 'view';
    const isEdit = mode === 'edit';
    const isCreate = mode === 'create';
    const [error, setError] = useState('');
    const [isShaking, setIsShaking] = useState(false);
    const [logs, setLogs] = useState([]);
    const [logsLoading, setLogsLoading] = useState(false);
    const [logsError, setLogsError] = useState('');

    // 拉取操作日志（仅查看模式）
    useEffect(() => {
        if (mode !== 'view' || !task?.id) return;
        let ignore = false;

        const fetchLogs = isTeamTask
            ? () => getTeamTaskLogsApi(teamCode, task.id)
            : () => getTaskLogsApi(task.id);

        const run = async () => {
            await Promise.resolve();
            if (ignore) return;
            setLogsLoading(true);
            setLogsError('');
            fetchLogs()
            .then(data => {
                if (ignore) return;
                setLogs(Array.isArray(data) ? data : []);
            })
            .catch(err => {
                if (ignore) return;
                if (err.status === HTTP_STATUS.FORBIDDEN) {
                    setLogsError('您无权查看此任务的操作日志');
                } else if (err.status === HTTP_STATUS.NOT_FOUND) {
                    setLogsError('任务不存在或已被删除');
                } else {
                    setLogsError(err.message || '加载操作日志失败');
                }
                setLogs([]);
            })
            .finally(() => {
                if (!ignore) setLogsLoading(false);
            });
        };

        run();
        return () => {
            ignore = true;
        };
    }, [mode, task?.id, isTeamTask, teamCode]);

    // 细粒度权限控制
    const canEditAll = !isTeamTask || currentUserRole === 'admin' || currentUserRole === 'owner';
    // Member 只能更新分配给自己的任务状态（加上 assignee 校验）
    const canEditStatusOnly = isTeamTask && currentUserRole === 'member' && String(task?.assignee_id) === String(currentUserId);

    // 辅助函数判断某个字段当前是否应该渲染为输入控件
    const renderAsInput = (fieldType) => {
        if (isView) return false;
        if (fieldType === 'status') return canEditAll || canEditStatusOnly;
        return canEditAll;
    };

    // 当用户开始输入时，自动清除错误状态
    const handleTitleChange = (e) => {
        const value = e.target.value;
        if (error && value.trim()) {
            setError('');
        }
        setTask({ ...task, title: value });
    };

    const handlePreSave = () => {
        if (!task.title || !task.title.trim()) {
            setError('任务标题不能为空');
            setIsShaking(true);
            setTimeout(() => setIsShaking(false), 500); // 震动完重置
            return;
        }
        onSave(); // 校验通过，调用父组件逻辑
    };

    // 依赖信息计算（特性开关控制）
    const predecessors = featureFlags.enableDependency
        ? (dependencies?.predecessors || [])
        : [];
    const hasIncompletePredecessors = predecessors.some(p => p.status !== 'done');

    const successors = featureFlags?.enableDependency
        ? (dependencies?.successors || [])
        : [];
    const hasDoneSuccessors = successors.some(s => s.status === 'done');
    const isBlockedBySuccessors = !isCreate && task?.status !== 'done' && hasDoneSuccessors;

    if (!isOpen || !task) return null;

    return (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden animate-in zoom-in duration-200">
                {/* 头部 */}
                <div className="p-6 border-b flex justify-between items-center bg-gray-50/50">
                    <h3 className="text-xl font-bold">
                        {isCreate ? '新建任务' : isEdit ? '编辑任务' : '任务详情'}
                    </h3>
                    <div className="flex items-center space-x-3">
                        {isView && (
                            <button onClick={onEdit} className="p-2 text-blue-600 hover:bg-blue-50 rounded-full">
                                <Edit2 size={18} />
                            </button>
                        )}
                        <button onClick={onClose} className="text-gray-400 hover:text-gray-800"><X /></button>
                    </div>
                </div>

                <div className="overflow-y-auto max-h-[55vh]">
                    <TaskFieldEditor
                        task={task}
                        setTask={setTask}
                        allTags={allTags}
                        teamMembers={teamMembers}
                        isTeamTask={isTeamTask}
                        currentUserRole={currentUserRole}
                        renderAsInput={renderAsInput}
                        error={error}
                        isShaking={isShaking}
                        onTitleChange={handleTitleChange}
                    />

                    {isView && (
                        <div className="pt-4 pb-2 border-t border-dashed border-gray-100 flex flex-col space-y-1">
                            <div className="flex justify-between text-[10px] text-gray-400 italic px-1">
                                <span>创建于: {formatFullTime(task.created_at)}</span>
                                <span>最后更新: {formatFullTime(task.updated_at)}</span>
                            </div>
                        </div>
                    )}

                    <TaskDependencySummary
                        predecessors={predecessors}
                        successors={successors}
                        onManageDependencies={onManageDependencies}
                        canManageDependencies={canManageDependencies}
                    />

                    {isView && (
                        <TaskLogTimeline
                            logs={logs}
                            isLoading={logsLoading}
                            error={logsError}
                        />
                    )}
                </div>

                {/* 底部按钮 */}
                {(canEditAll || canEditStatusOnly) && (
                    <div className="p-6 bg-gray-50 border-t flex gap-3">
                        {isEdit && canEditAll && (
                            <button onClick={onDelete} className="px-4 py-2 text-red-500 font-medium hover:bg-red-50 rounded-lg transition-colors">
                                删除
                            </button>
                        )}
                        <button
                            onClick={onClose}
                            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-white transition-colors"
                        >
                            取消
                        </button>
                        {isView ? (
                            <button
                                onClick={onClose}
                                className="flex-1 px-4 py-2 rounded-lg font-bold shadow-lg transition-all active:scale-95 bg-blue-600 text-white hover:bg-blue-700"
                            >
                                确认
                            </button>
                        ) : (!isCreate && hasIncompletePredecessors && task.status !== 'done') ? (
                            <button
                                disabled
                                title="有未完成的前置任务，无法完成"
                                className="flex-1 px-4 py-2 rounded-lg font-bold bg-gray-300 text-gray-500 cursor-not-allowed"
                            >
                                无法完成（前置未完成）
                            </button>
                        ) : isBlockedBySuccessors ? (
                            <button
                                disabled
                                title="有已完成的后继任务，无法回退状态"
                                className="flex-1 px-4 py-2 rounded-lg font-bold bg-gray-300 text-gray-500 cursor-not-allowed"
                            >
                                无法回退（后继已完成）
                            </button>
                        ) : (
                            <button
                                onClick={handlePreSave}
                                className={`flex-1 px-4 py-2 rounded-lg font-bold shadow-lg transition-all active:scale-95
                                ${isCreate ? 'bg-blue-600 text-white hover:bg-blue-700' : 'bg-blue-600 text-white hover:bg-blue-700'}
                                `}
                            >
                                {canEditStatusOnly ? '仅更新状态' : (isCreate ? '立即创建' : '保存修改')}
                            </button>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
};

export default TaskModal;
