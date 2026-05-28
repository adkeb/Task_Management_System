// /frontend/merged/src/components/DependencyManager.jsx
import React, { useState, useEffect } from 'react';
import { X, Link, Unlink, AlertCircle, Search, Loader2, ChevronRight, ChevronDown, GitBranch } from 'lucide-react';

const DependencyManager = ({
    isOpen,
    onClose,
    taskId,
    taskTitle,
    onAddDependency,
    onRemoveDependency,
    loadDependencies,
    isTeamTask = false,
    teamId = null,
    currentUserId = null,
    canManage = true,
    availableTasks = []
}) => {
    const [predecessors, setPredecessors] = useState([]);
    const [successors, setSuccessors] = useState([]);
    const [loading, setLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState('');
    const [showAddPanel, setShowAddPanel] = useState(false);
    const [addingTo, setAddingTo] = useState(null);
    const [selectedTaskId, setSelectedTaskId] = useState(null);
    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState(null);
    const [expandedTasks, setExpandedTasks] = useState(new Set());

    useEffect(() => {
        if (isOpen && taskId) {
            fetchDependencies();
        }
    }, [isOpen, taskId]);

    const fetchDependencies = async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await loadDependencies();
            setPredecessors(data.predecessors || []);
            setSuccessors(data.successors || []);
        } catch (err) {
            setError(err.data?.error || err.message || '加载依赖关系失败');
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    const handleAdd = async () => {
        if (!selectedTaskId) return;
        setSubmitting(true);
        try {
            const success = await onAddDependency(selectedTaskId);
            if (success) {
                await fetchDependencies();
                setShowAddPanel(false);
                setSelectedTaskId(null);
                setSearchTerm('');
            }
        } finally {
            setSubmitting(false);
        }
    };

    const handleRemove = async (dependsOnId) => {
        if (!confirm('确定要移除这个依赖关系吗？')) return;
        setSubmitting(true);
        try {
            const success = await onRemoveDependency(dependsOnId);
            if (success) {
                await fetchDependencies();
            }
        } finally {
            setSubmitting(false);
        }
    };

    const toggleExpand = (id) => {
        const newSet = new Set(expandedTasks);
        if (newSet.has(id)) {
            newSet.delete(id);
        } else {
            newSet.add(id);
        }
        setExpandedTasks(newSet);
    };

    const getStatusBadge = (status) => {
        const statusConfig = {
            pending: { label: '待处理', color: '#f59e0b', bg: '#fef3c7' },
            in_progress: { label: '进行中', color: '#3b82f6', bg: '#eff6ff' },
            done: { label: '已完成', color: '#10b981', bg: '#d1fae5' }
        };
        const config = statusConfig[status] || statusConfig.pending;
        return (
            <span 
                className="text-xs px-2 py-0.5 rounded-full"
                style={{ backgroundColor: config.bg, color: config.color }}
            >
                {config.label}
            </span>
        );
    };

    const getFilteredAvailableTasks = () => {
        let tasks = availableTasks.filter(t => t.id !== taskId);
        const existingIds = new Set(predecessors.map(p => p.id));
        tasks = tasks.filter(t => !existingIds.has(t.id));
        
        if (searchTerm) {
            const term = searchTerm.toLowerCase();
            tasks = tasks.filter(t => 
                t.title?.toLowerCase().includes(term) || 
                t.id?.toString().includes(term)
            );
        }
        return tasks;
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl w-full max-w-3xl max-h-[85vh] overflow-hidden">
                {/* Header */}
                <div className="px-6 py-4 bg-gradient-to-r from-blue-50 to-indigo-50 border-b flex justify-between items-center">
                    <div>
                        <div className="flex items-center gap-2">
                            <GitBranch size={20} className="text-blue-600" />
                            <h3 className="font-bold text-gray-800 text-lg">任务依赖关系</h3>
                        </div>
                        <p className="text-sm text-gray-500 mt-0.5 truncate max-w-md">
                            {taskTitle}
                        </p>
                    </div>
                    <button 
                        onClick={onClose} 
                        className="text-gray-400 hover:text-gray-600 transition-colors"
                    >
                        <X size={20} />
                    </button>
                </div>

                {/* Content */}
                <div className="p-6 overflow-y-auto max-h-[calc(85vh-140px)]">
                    {loading ? (
                        <div className="flex justify-center py-12">
                            <Loader2 className="animate-spin text-blue-600" size={32} />
                        </div>
                    ) : error ? (
                        <div className="text-center py-12 text-red-500">
                            <AlertCircle size={48} className="mx-auto mb-3" />
                            <p>{error}</p>
                            <button 
                                onClick={fetchDependencies}
                                className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg"
                            >
                                重试
                            </button>
                        </div>
                    ) : (
                        <div className="space-y-6">
                            {/* 前置任务 */}
                            <div className="border rounded-xl overflow-hidden">
                                <div className="bg-amber-50 px-4 py-3 border-b flex justify-between items-center">
                                    <div className="flex items-center gap-2">
                                        <Link size={18} className="text-amber-600" />
                                        <h4 className="font-bold text-gray-800">前置任务</h4>
                                        <span className="text-xs text-gray-500">
                                            （需要先完成这些任务）
                                        </span>
                                    </div>
                                    {canManage && (
                                        <button
                                            onClick={() => {
                                                setAddingTo('predecessor');
                                                setShowAddPanel(true);
                                            }}
                                            className="px-3 py-1 bg-amber-100 text-amber-700 rounded-lg text-sm font-medium hover:bg-amber-200 transition-colors"
                                            disabled={submitting}
                                        >
                                            + 添加前置任务
                                        </button>
                                    )}
                                </div>
                                
                                <div className="divide-y divide-gray-100 max-h-64 overflow-y-auto">
                                    {predecessors.length === 0 ? (
                                        <div className="px-4 py-8 text-center text-gray-400 text-sm">
                                            暂无前置任务
                                        </div>
                                    ) : (
                                        predecessors.map(pred => (
                                            <div key={pred.id} className="p-3 hover:bg-gray-50">
                                                <div className="flex items-center justify-between">
                                                    <div className="flex items-center gap-3 flex-1">
                                                        <button 
                                                            onClick={() => toggleExpand(pred.id)}
                                                            className="text-gray-400 hover:text-gray-600"
                                                        >
                                                            {expandedTasks.has(pred.id) ? 
                                                                <ChevronDown size={16} /> : 
                                                                <ChevronRight size={16} />
                                                            }
                                                        </button>
                                                        <div className="flex-1">
                                                            <div className="flex items-center gap-2 flex-wrap">
                                                                <span className="font-medium text-gray-800">
                                                                    #{pred.id} {pred.title}
                                                                </span>
                                                                {getStatusBadge(pred.status)}
                                                                {pred.status === 'done' && (
                                                                    <span className="text-xs text-green-600 bg-green-50 px-2 py-0.5 rounded-full">
                                                                        ✅ 已完成
                                                                    </span>
                                                                )}
                                                            </div>
                                                            {pred.deadline && (
                                                                <p className="text-xs text-gray-400 mt-1">
                                                                    截止: {new Date(pred.deadline).toLocaleDateString()}
                                                                </p>
                                                            )}
                                                        </div>
                                                    </div>
                                                    {canManage && (
                                                        <button
                                                            onClick={() => handleRemove(pred.id)}
                                                            className="p-1.5 text-gray-400 hover:text-red-500 rounded-lg transition-colors"
                                                            title="移除依赖"
                                                        >
                                                            <Unlink size={16} />
                                                        </button>
                                                    )}
                                                </div>
                                            </div>
                                        ))
                                    )}
                                </div>
                            </div>

                            {/* 后置任务 */}
                            <div className="border rounded-xl overflow-hidden">
                                <div className="bg-blue-50 px-4 py-3 border-b">
                                    <div className="flex items-center gap-2">
                                        <Link size={18} className="text-blue-600 transform rotate-180" />
                                        <h4 className="font-bold text-gray-800">后置任务</h4>
                                        <span className="text-xs text-gray-500">
                                            （依赖此任务才能完成的任务）
                                        </span>
                                    </div>
                                </div>
                                
                                <div className="divide-y divide-gray-100 max-h-64 overflow-y-auto">
                                    {successors.length === 0 ? (
                                        <div className="px-4 py-8 text-center text-gray-400 text-sm">
                                            暂未被其他任务依赖
                                        </div>
                                    ) : (
                                        successors.map(succ => (
                                            <div key={succ.id} className="p-3 hover:bg-gray-50">
                                                <div className="flex items-center gap-3">
                                                    <div className="w-6"></div>
                                                    <div>
                                                        <div className="flex items-center gap-2 flex-wrap">
                                                            <span className="font-medium text-gray-800">
                                                                #{succ.id} {succ.title}
                                                            </span>
                                                            {getStatusBadge(succ.status)}
                                                        </div>
                                                        {succ.deadline && (
                                                            <p className="text-xs text-gray-400 mt-1">
                                                                截止: {new Date(succ.deadline).toLocaleDateString()}
                                                            </p>
                                                        )}
                                                    </div>
                                                </div>
                                            </div>
                                        ))
                                    )}
                                </div>
                            </div>

                            {/* 依赖规则提示 */}
                            <div className="bg-gray-50 rounded-lg p-3 text-xs text-gray-500">
                                <p className="font-medium mb-1">📌 依赖规则：</p>
                                <ul className="list-disc list-inside space-y-0.5">
                                    <li>个人任务只能依赖自己的其他个人任务</li>
                                    <li>团队任务只能依赖同一团队的其他任务</li>
                                    <li>不能添加会导致循环依赖的关系</li>
                                    <li>存在未完成前置任务时，不能将任务标记为完成</li>
                                </ul>
                            </div>
                        </div>
                    )}
                </div>

                {/* 添加依赖面板 */}
                {showAddPanel && (
                    <div className="border-t p-4 bg-gray-50">
                        <div className="flex justify-between items-center mb-3">
                            <h4 className="font-medium text-gray-800">
                                添加前置任务
                            </h4>
                            <button 
                                onClick={() => {
                                    setShowAddPanel(false);
                                    setSelectedTaskId(null);
                                    setSearchTerm('');
                                }}
                                className="text-gray-400 hover:text-gray-600"
                            >
                                <X size={18} />
                            </button>
                        </div>
                        
                        <div className="flex gap-2">
                            <div className="flex-1 relative">
                                <input
                                    type="text"
                                    placeholder="搜索任务标题或ID..."
                                    value={searchTerm}
                                    onChange={(e) => setSearchTerm(e.target.value)}
                                    className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
                                />
                                <Search size={16} className="absolute right-3 top-3 text-gray-400" />
                            </div>
                            <select
                                value={selectedTaskId || ''}
                                onChange={(e) => setSelectedTaskId(Number(e.target.value))}
                                className="px-4 py-2 border rounded-lg bg-white focus:ring-2 focus:ring-blue-500 outline-none min-w-[150px]"
                            >
                                <option value="">选择任务</option>
                                {getFilteredAvailableTasks().map(task => (
                                    <option key={task.id} value={task.id}>
                                        #{task.id} {task.title.substring(0, 30)}
                                    </option>
                                ))}
                            </select>
                            <button
                                onClick={handleAdd}
                                disabled={!selectedTaskId || submitting}
                                className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-300 transition-colors"
                            >
                                {submitting ? <Loader2 size={16} className="animate-spin" /> : '添加'}
                            </button>
                        </div>
                        
                        {getFilteredAvailableTasks().length === 0 && searchTerm && (
                            <p className="text-sm text-gray-400 mt-2">未找到匹配的任务</p>
                        )}
                        {getFilteredAvailableTasks().length === 0 && !searchTerm && (
                            <p className="text-sm text-gray-400 mt-2">暂无可添加的任务</p>
                        )}
                    </div>
                )}

                {/* Footer */}
                <div className="px-6 py-4 bg-gray-50 border-t flex justify-end">
                    <button
                        onClick={onClose}
                        className="px-5 py-2 bg-white border border-gray-200 text-gray-700 font-bold rounded-xl hover:bg-gray-100 transition-all"
                    >
                        关闭
                    </button>
                </div>
            </div>
        </div>
    );
};

export default DependencyManager;