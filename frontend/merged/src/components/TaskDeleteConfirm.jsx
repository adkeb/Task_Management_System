// /frontend/merged/src/components/TaskDeleteConfirm.jsx
import React, { useState } from 'react';
import { X, AlertTriangle, Trash2, Link, GitBranch } from 'lucide-react';

const TaskDeleteConfirm = ({
    isOpen,
    onClose,
    task,
    onDelete
}) => {
    const [cascadeMode, setCascadeMode] = useState(false);
    const [confirmText, setConfirmText] = useState('');

    if (!isOpen || !task) return null;

    const hasPredecessors = (task.dependency_count?.predecessors || 0) > 0;
    const hasSuccessors = (task.dependency_count?.successors || 0) > 0;
    const hasDependencies = hasPredecessors || hasSuccessors;
    
    const handleConfirm = () => {
        if (confirmText === '确认删除') {
            onDelete(cascadeMode);
        }
    };

    const canConfirm = confirmText === '确认删除';

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl w-full max-w-md overflow-hidden">
                {/* Header */}
                <div className="px-6 py-4 bg-red-50 border-b border-red-100 flex justify-between items-center">
                    <div className="flex items-center gap-2">
                        <Trash2 size={20} className="text-red-500" />
                        <h3 className="font-bold text-gray-800">删除任务确认</h3>
                    </div>
                    <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
                        <X size={18} />
                    </button>
                </div>

                <div className="p-6">
                    {/* 任务信息 */}
                    <div className="bg-gray-50 rounded-lg p-3 mb-4">
                        <p className="text-sm text-gray-500 mb-1">即将删除：</p>
                        <p className="font-medium text-gray-800">
                            #{task.id} {task.title}
                        </p>
                    </div>

                    {/* 依赖关系警告 */}
                    {hasDependencies && (
                        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 mb-4">
                            <div className="flex items-start gap-2">
                                <GitBranch size={16} className="text-amber-600 mt-0.5" />
                                <div>
                                    <p className="text-sm font-medium text-amber-800">该任务存在依赖关系</p>
                                    <div className="flex gap-3 mt-1 text-xs text-amber-700">
                                        {hasPredecessors && (
                                            <span>📋 前置任务: {task.dependency_count?.predecessors} 个</span>
                                        )}
                                        {hasSuccessors && (
                                            <span>🔗 后置任务: {task.dependency_count?.successors} 个</span>
                                        )}
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* 删除模式选择 */}
                    {hasDependencies && (
                        <div className="mb-4">
                            <p className="text-sm font-semibold text-gray-700 mb-2">删除方式：</p>
                            <div className="space-y-2">
                                <label className="flex items-start gap-3 p-3 border rounded-lg cursor-pointer hover:bg-gray-50 transition-colors">
                                    <input
                                        type="radio"
                                        name="deleteMode"
                                        checked={!cascadeMode}
                                        onChange={() => setCascadeMode(false)}
                                        className="mt-0.5"
                                    />
                                    <div className="flex-1">
                                        <p className="font-medium text-gray-800">仅删除当前任务</p>
                                        <p className="text-xs text-gray-500 mt-0.5">
                                            后置任务将打上<span className="text-amber-600">"失前置"</span>标签，
                                            并继承被删除任务的前置任务
                                        </p>
                                    </div>
                                </label>
                                <label className="flex items-start gap-3 p-3 border rounded-lg cursor-pointer hover:bg-red-50 transition-colors">
                                    <input
                                        type="radio"
                                        name="deleteMode"
                                        checked={cascadeMode}
                                        onChange={() => setCascadeMode(true)}
                                        className="mt-0.5"
                                    />
                                    <div className="flex-1">
                                        <p className="font-medium text-red-600">级联删除 <span className="text-xs font-normal text-red-500">（危险）</span></p>
                                        <p className="text-xs text-gray-500 mt-0.5">
                                            递归删除该任务及其依赖链上的所有后置任务
                                        </p>
                                    </div>
                                </label>
                            </div>
                        </div>
                    )}

                    {/* 级联删除警告 */}
                    {cascadeMode && (
                        <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4">
                            <div className="flex items-start gap-2">
                                <AlertTriangle size={16} className="text-red-500 mt-0.5" />
                                <div>
                                    <p className="text-sm font-medium text-red-700">⚠️ 级联删除警告</p>
                                    <p className="text-xs text-red-600 mt-1">
                                        此操作将删除该任务以及所有直接或间接依赖它的任务，
                                        删除后无法恢复！
                                    </p>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* 无依赖时的简单警告 */}
                    {!hasDependencies && (
                        <div className="bg-gray-50 rounded-lg p-3 mb-4">
                            <p className="text-sm text-gray-600 flex items-center gap-2">
                                <AlertTriangle size={16} className="text-gray-500" />
                                删除后无法恢复，请确认是否继续
                            </p>
                        </div>
                    )}

                    {/* 确认输入 */}
                    <div className="mb-2">
                        <label className="block text-sm font-semibold text-gray-700 mb-2">
                            请输入 <span className="text-red-600">确认删除</span> 以确认操作
                        </label>
                        <input
                            type="text"
                            value={confirmText}
                            onChange={(e) => setConfirmText(e.target.value)}
                            placeholder='输入"确认删除"'
                            className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-red-500 outline-none"
                            autoFocus
                        />
                    </div>
                </div>

                {/* Footer */}
                <div className="px-6 py-4 bg-gray-50 border-t flex justify-end gap-3">
                    <button
                        onClick={onClose}
                        className="px-4 py-2 bg-white border border-gray-200 text-gray-600 rounded-lg hover:bg-gray-100 transition-colors"
                    >
                        取消
                    </button>
                    <button
                        onClick={handleConfirm}
                        disabled={!canConfirm}
                        className={`px-5 py-2 rounded-lg font-bold transition-all flex items-center gap-2 ${
                            canConfirm
                                ? 'bg-red-600 text-white hover:bg-red-700'
                                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
                        }`}
                    >
                        <Trash2 size={16} />
                        确认删除{cascadeMode ? '（级联）' : ''}
                    </button>
                </div>
            </div>
        </div>
    );
};

export default TaskDeleteConfirm;