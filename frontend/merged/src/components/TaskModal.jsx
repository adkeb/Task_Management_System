import React, { useState, useRef, useEffect } from 'react';
import { X, Edit2, Clock } from 'lucide-react';
import { PriorityTag, StatusTag, TaskTag } from './TaskTags';
import { formatFullTime } from '../utils/time';
import { TAG_CONFIG, TASK_CONFIG, LOG_TYPE_DISPLAY } from '../constants/index';
import featureFlags from '../constants/featureFlags';
import { HTTP_STATUS } from '../api/const';
import { getTaskLogsApi } from '../api/tasks';
import { getTeamTaskLogsApi } from '../api/teams';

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
    if (!isOpen || !task) return null;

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

        const fetchLogs = isTeamTask
            ? () => getTeamTaskLogsApi(teamCode, task.id)
            : () => getTaskLogsApi(task.id);

        setLogsLoading(true);
        setLogsError('');
        fetchLogs()
            .then(data => {
                setLogs(Array.isArray(data) ? data : []);
            })
            .catch(err => {
                if (err.status === HTTP_STATUS.FORBIDDEN) {
                    setLogsError('您无权查看此任务的操作日志');
                } else if (err.status === HTTP_STATUS.NOT_FOUND) {
                    setLogsError('任务不存在或已被删除');
                } else {
                    setLogsError(err.message || '加载操作日志失败');
                }
                setLogs([]);
            })
            .finally(() => setLogsLoading(false));
    }, [mode, task?.id, isTeamTask, teamCode]);

    // 细粒度权限控制
    const canEditAll = !isTeamTask || currentUserRole === 'admin' || currentUserRole === 'owner';
    // Member 只能更新分配给自己的任务状态（加上 assignee 校验）
    const canEditStatusOnly = isTeamTask && currentUserRole === 'member' && String(task.assignee_id) === String(currentUserId);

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

    // 保存原始状态，用于检测是否从 done 回退
    const originalStatusRef = useRef(null);
    useEffect(() => {
        if (isEdit && task?.status) {
            originalStatusRef.current = task.status;
        }
    }, [isEdit, task?.id]);

    // 依赖信息计算（特性开关控制）
    const predecessors = featureFlags.enableDependency
        ? (dependencies?.predecessors || [])
        : [];
    const hasIncompletePredecessors = predecessors.some(p => p.status !== 'done');

    const successors = featureFlags?.enableDependency
        ? (dependencies?.successors || [])
        : [];
    const hasDoneSuccessors = successors.some(s => s.status === 'done');
    const isRevertingFromDone = originalStatusRef.current === 'done' && task?.status !== 'done';
    const isBlockedBySuccessors = !isCreate && isRevertingFromDone && hasDoneSuccessors;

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

                {/* 内容区 */}
                <div className="p-6 space-y-4">

                    {/* 标题 */}
                    {/* 标题部分 */}
                    <div className="relative">
                        <label className="text-xs font-bold uppercase text-gray-400">
                            任务标题 {renderAsInput('title') && <span className="text-red-500">*</span>}
                        </label>

                        {renderAsInput('title') ? (
                            <div className={isShaking ? 'animate-shake' : ''}>
                                <input
                                    value={task.title}
                                    onChange={handleTitleChange}
                                    className="w-full py-1 outline-none text-lg font-medium bg-transparent border-b-2 border-blue-500 focus:border-blue-700 transition-all duration-300"
                                    placeholder="请输入任务标题"
                                />
                                {/* 标题为空的错误提示 */}
                                {error && (
                                    <p className="text-red-500 text-[10px] mt-1 font-bold animate-in fade-in slide-in-from-top-1">
                                        {error}
                                    </p>
                                )}
                            </div>
                        ) : (
                            <p className="text-lg font-medium text-gray-800 border-b-2 border-transparent py-1 break-all">
                                {task.title}
                            </p>
                        )}
                    </div>

                    {/* 描述 */}
                    <div className="relative">
                        <label className="block text-xs font-bold text-gray-400 uppercase mb-2">任务描述</label>
                        {renderAsInput('description') ? (
                            <>
                                <textarea
                                    value={task.description || ''}
                                    onChange={(e) => setTask({ ...task, description: e.target.value })}
                                    rows="4"
                                    maxLength={TASK_CONFIG.MAX_DESCRIPTION_LENGTH}
                                    className="w-full px-4 py-2 border border-blue-100 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none resize-none bg-blue-50/20"
                                    placeholder="描述一下这个任务..."
                                ></textarea>
                                <span className="absolute bottom-2 right-2 text-[10px] text-gray-400">
                                    {(task.description || '').length}/{TASK_CONFIG.MAX_DESCRIPTION_LENGTH}
                                </span>
                            </>
                        ) : (
                            <p className="text-gray-700 bg-gray-50 p-3 rounded-lg min-h-[100px] text-sm leading-relaxed break-all">
                                {task.description || "暂无描述"}
                            </p>
                        )}
                    </div>

                    {/* 状态与优先级 */}
                    <div className="grid grid-cols-2 gap-6">
                        <div>
                            <label className="block text-xs font-bold text-gray-400 uppercase mb-2">状态</label>
                            {renderAsInput('status') ? (
                                <select
                                    value={task.status}
                                    onChange={(e) => setTask({ ...task, status: e.target.value })}
                                    className="w-full px-3 py-2 border border-blue-100 rounded-lg outline-none cursor-pointer bg-white"
                                >
                                    <option value="pending">待处理</option>
                                    <option value="in_progress">进行中</option>
                                    <option value="done">已完成</option>
                                </select>
                            ) : (
                                <div className="py-2"><StatusTag status={task.status} /></div>
                            )}
                        </div>
                        <div>
                            <label className="block text-xs font-bold text-gray-400 uppercase mb-2">优先级</label>
                            {renderAsInput('priority') ? (
                                <select
                                    value={task.priority}
                                    onChange={(e) => setTask({ ...task, priority: e.target.value })}
                                    className="w-full px-3 py-2 border border-blue-100 rounded-lg outline-none cursor-pointer bg-white"
                                >
                                    <option value="low">LOW</option>
                                    <option value="medium">MEDIUM</option>
                                    <option value="high">HIGH</option>
                                </select>
                            ) : (
                                <div className="py-1"><PriorityTag priority={task.priority} /></div>
                            )}
                        </div>
                    </div>

                    {/* 团队任务：指派人与权限 */}
                    {isTeamTask && (
                        <div className="pt-2 border-t border-gray-100">
                            <label className="block text-xs font-bold text-gray-400 uppercase mb-2">任务执行人 (Assignee)</label>
                            {renderAsInput('assignee') && (currentUserRole === 'admin' || currentUserRole === 'owner') ? (
                                <select
                                    value={task.assignee_id || ''}
                                    onChange={(e) => setTask({ ...task, assignee_id: e.target.value })}
                                    className="w-full px-3 py-2 border border-purple-100 rounded-lg outline-none cursor-pointer bg-white"
                                >
                                    <option value="">-- 未指派 --</option>
                                    {teamMembers.map(member => (
                                        <option key={member.id} value={member.id}>
                                            {member.nickname || member.username} {member.role === 'Owner' || member.role === 'Admin' ? `(${member.role})` : ''}
                                        </option>
                                    ))}
                                </select>
                            ) : (
                                <div className="py-2 text-sm text-gray-700 bg-gray-50 px-3 rounded-lg border border-gray-100">
                                    {teamMembers.find(m => String(m.id) === String(task.assignee_id))?.nickname || 
                                     teamMembers.find(m => String(m.id) === String(task.assignee_id))?.username || 
                                     <span className="text-gray-400 italic">尚未指派执行人</span>}
                                </div>
                            )}
                        </div>
                    )}

                    {/* 标签字段 */}
                    <div className="relative">
                        <label className="block text-xs font-bold text-gray-400 uppercase mb-2">
                            所属标签 {allTags.length >= TAG_CONFIG.MAX_COUNT && <span className="text-[10px] normal-case font-normal">(已达上限)</span>}
                        </label>

                        {renderAsInput('tag') ? (
                            <div className="flex flex-wrap gap-2 p-3 bg-gray-50/50 rounded-xl border border-dashed border-gray-200">
                                {/* “无标签” 选项 */}
                                <TaskTag
                                    tag={null}
                                    isSelected={!task.tag_id}
                                    onClick={() => setTask({ ...task, tag_id: null })}
                                />

                                {/* 动态渲染所有已购标签 */}
                                {allTags.map(tag => (
                                    <TaskTag
                                        key={tag.id}
                                        tag={tag}
                                        isSelected={task.tag_id === tag.id}
                                        onClick={() => setTask({ ...task, tag_id: tag.id })}
                                    />
                                ))}

                                {/* 如果标签太少，引导 */}
                                {allTags.length === 0 && (
                                    <span className="text-[10px] text-gray-400 py-1">暂无自定义标签，前往个人设置添加</span>
                                )}
                            </div>
                        ) : (
                            <div className="py-1">
                                <TaskTag tag={allTags.find(t => t.id === task.tag_id)} isSelected={true} />
                            </div>
                        )}
                    </div>
                    {/* 截止时间 */}
                    <div>
                        <label className="block text-xs font-bold text-gray-400 uppercase mb-2">截止时间</label>
                        {renderAsInput('deadline') ? (
                            <input
                                type="datetime-local"
                                value={task.deadline ? task.deadline.slice(0, 16).replace(' ', 'T') : ''}
                                onChange={(e) => setTask({ ...task, deadline: e.target.value })}
                                className="w-full px-3 py-2 border border-blue-100 rounded-lg outline-none bg-white"
                            />
                        ) : (
                            <div className="flex items-center text-sm text-gray-700 py-1">
                                <Clock size={14} className="mr-2 text-gray-400" />
                                {formatFullTime(task.deadline)}
                            </div>
                        )}
                    </div>
                </div>

                {/* 底部时间信息 */}
                {isView && (
                    <div className="pt-4 pb-2 border-t border-dashed border-gray-100 flex flex-col space-y-1">
                        <div className="flex justify-between text-[10px] text-gray-400 italic px-1">
                            <span>创建于: {formatFullTime(task.created_at)}</span>
                            <span>最后更新: {formatFullTime(task.updated_at)}</span>
                        </div>
                    </div>
                )}

                {/* 依赖关系面板（特性开关控制） */}
                {featureFlags.enableDependency && (predecessors.length > 0 || (dependencies?.successors || []).length > 0) && (
                    <div className="border rounded-xl p-3 bg-gray-50">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-bold text-gray-600">任务依赖关系</span>
                            {onManageDependencies && canManageDependencies && (
                                <button onClick={onManageDependencies}
                                    className="text-xs text-blue-600 hover:underline">管理依赖</button>
                            )}
                        </div>
                        {predecessors.length > 0 && (
                            <div className="mb-1">
                                <span className="text-xs text-amber-600 font-medium">前置任务 ({predecessors.length})：</span>
                                {predecessors.map(p => (
                                    <div key={p.id} className="text-xs ml-2 text-gray-600">
                                        #{p.id} {p.title} {p.status === 'done' ? '✓' : '(未完成)'}
                                    </div>
                                ))}
                            </div>
                        )}
                        {(dependencies?.successors || []).length > 0 && (
                            <div>
                                <span className="text-xs text-blue-600 font-medium">后继任务 ({(dependencies?.successors || []).length})：</span>
                                {(dependencies?.successors || []).map(s => (
                                    <div key={s.id} className="text-xs ml-2 text-gray-600">
                                        #{s.id} {s.title}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {/* 操作日志区域（仅查看模式） */}
                {isView && (
                    <div className="border-t border-gray-100 pt-4 mt-2">
                        <h4 className="text-sm font-bold text-gray-500 mb-3 flex items-center gap-1">
                            <Clock size={14} />
                            操作日志
                        </h4>

                        {logsLoading && (
                            <p className="text-sm text-gray-400 py-4 text-center">加载中...</p>
                        )}

                        {logsError && (
                            <p className="text-sm text-red-500 bg-red-50 rounded-lg px-3 py-2">{logsError}</p>
                        )}

                        {!logsLoading && !logsError && logs.length === 0 && (
                            <p className="text-sm text-gray-400 py-4 text-center">暂无操作记录</p>
                        )}

                        {!logsLoading && !logsError && logs.length > 0 && (
                            <div className="rounded-lg border border-gray-100 bg-gray-50/50 p-2">
                                <ul className="space-y-1">
                                    {logs.map(log => (
                                        <li key={log.id} className="flex items-start gap-3 text-xs py-2 px-2 border-b border-gray-100 last:border-0">
                                            <span className="text-gray-400 whitespace-nowrap">{formatFullTime(log.created_at)}</span>
                                            <span className="font-medium text-gray-600 min-w-0">{log.actor_name}</span>
                                            <span className="bg-gray-200 text-gray-600 px-1.5 py-0.5 rounded whitespace-nowrap text-[11px]">
                                                {LOG_TYPE_DISPLAY[log.log_type] || log.log_type}
                                            </span>
                                            <span className="text-gray-500 break-all">{log.content}</span>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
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