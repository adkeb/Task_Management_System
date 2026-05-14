import React from 'react';
import { Edit2, Trash2, User } from 'lucide-react';
import { PriorityTag, StatusTag } from './TaskTags';
import { formatRelativeTime, formatDeadlineWithWeek } from '../utils/time';
import { TAG_CONFIG } from '../constants/index';


const TaskCard = ({
    task,
    isManagementMode,
    isSelected,
    isLoading,
    hideActions = false,
    onCardClick,
    onSelectChange,
    onEditClick,
    onDeleteClick
    onManageDependencies,      
    canManageDependencies = false,  
    showDependencyBadge = true      
}) => {
    const tag = task.tag || {};
    const hasTag = tag.id && tag.name && tag.color;
    const tagColor = hasTag ? tag.color : TAG_CONFIG.DEFAULT_COLOR; // 如果没有标签，使用默认

    return (
        <div
            onClick={() => onCardClick(task)}
            className={`relative group bg-white p-3 md:p-5 rounded-xl border transition-all duration-300 cursor-pointer
                hover:-translate-y-1 hover:shadow-lg active:scale-[0.98]
                ${isManagementMode ? 'border-blue-200 ring-2 ring-blue-50' : 'border-gray-100'}
                ${isLoading ? 'opacity-70' : 'opacity-100'}
            `}
        >
            {/* 选中时的半透明遮罩 */}
            {isSelected && (
                <div className="absolute inset-0 bg-black/5 rounded-xl pointer-events-none"></div>
            )}

            <div className="flex justify-between items-center mb-1 md:mb-3">
                <div className="flex items-center space-x-2 truncate">
                    {/* 彩色书签标记 */}
                    {hasTag && (
                        <div
                            className="w-1 md:w-1.5 h-4 md:h-5 rounded-full shrink-0"
                            style={{ backgroundColor: tagColor }}
                        ></div>
                    )}
                    <h4 className="font-bold text-gray-800 text-sm md:text-lg truncate pr-2 leading-tight" title={task.title}>
                        {task.title}
                    </h4>
                    {task.sourceLabel && (
                        <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold shrink-0 ${
                            task.sourceType === 'team'
                                ? 'bg-indigo-100 text-indigo-700 border border-indigo-200'
                                : 'bg-emerald-100 text-emerald-700 border border-emerald-200'
                        }`}>
                            {task.sourceLabel}
                        </span>
                    )}
                </div>

                <div className="flex items-center space-x-1 md:space-x-2 shrink-0">
                    <PriorityTag priority={task.priority} />

                    {isManagementMode && (
                        <input
                            type="checkbox"
                            checked={isSelected}
                            onClick={(e) => e.stopPropagation()} // 防止触发卡片详情
                            onChange={() => onSelectChange(task.id)}
                            className="w-4 h-4 md:w-5 md:h-5 cursor-pointer accent-blue-600"
                        />
                    )}
                </div>
            </div>

            <p className="text-gray-500 text-[11px] md:text-sm line-clamp-1 md:line-clamp-2 mb-2 md:mb-4 h-4 md:h-10">
                {task.description || "暂无描述"}
            </p>

            <p className="text-gray-400 text-[10px] mb-3 font-medium uppercase tracking-wider flex justify-between items-center">
                <span>更新于 {formatRelativeTime(task.updated_at)}</span>
                {task.assignee_name && (
                    <span className="flex items-center gap-1 bg-purple-50 text-purple-600 px-1.5 py-0.5 rounded-md font-bold">
                        <User size={10} />
                        {task.assignee_name}
                    </span>
                )}
            </p>

            <div className="flex justify-between items-center text-xs mt-4">
                <div className="flex items-center space-x-2 text-gray-400">
                    <StatusTag status={task.status} />
                    <span className="ml-auto font-medium">
                        {task.deadline ? formatDeadlineWithWeek(task.deadline) : ''}
                    </span>
                </div>

                {/* 悬浮操作条 */}
                {(!isManagementMode && !hideActions) && (
                    <div className="opacity-0 group-hover:opacity-100 transition-opacity flex space-x-1">
                        <button
                            onClick={(e) => { e.stopPropagation(); onEditClick(task); }}
                            className="p-1.5 hover:bg-blue-50 rounded-lg text-blue-600 transition-colors"
                        >
                            <Edit2 size={14} />
                        </button>
                        <button
                            onClick={(e) => { e.stopPropagation(); onDeleteClick(task.id); }}
                            className="p-1.5 hover:bg-red-50 rounded-lg text-red-600 transition-colors"
                        >
                            <Trash2 size={14} />
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
    // 获取依赖数量
    const dependencyCount = task.dependency_count || { predecessors: 0, successors: 0 };
    const hasIncompletePredecessors = dependencyCount.predecessors > 0 && task.status !== 'done';

    return (
        <div className={`... ${hasIncompletePredecessors ? 'border-l-4 border-l-amber-400' : ''}`}>
            {/* 在标题行添加依赖徽章 */}
            <div className="flex justify-between items-center mb-1 md:mb-3">
                <div className="flex items-center space-x-2 truncate">
                    {/* ... 现有内容 ... */}
                    
                    {/* 依赖徽章 */}
                    {showDependencyBadge && (dependencyCount.predecessors > 0 || dependencyCount.successors > 0) && (
                        <div className="flex items-center gap-1 shrink-0">
                            {dependencyCount.predecessors > 0 && (
                                <span className="text-[10px] px-1.5 py-0.5 bg-amber-100 text-amber-700 rounded-full">
                                    📋 {dependencyCount.predecessors}
                                </span>
                            )}
                            {dependencyCount.successors > 0 && (
                                <span className="text-[10px] px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full">
                                    🔗 {dependencyCount.successors}
                                </span>
                            )}
                        </div>
                    )}
                </div>
                {/* ... */}
            </div>

            {/* 悬浮操作条中添加依赖管理按钮 */}
            {(!isManagementMode && !hideActions) && (
                <div className="opacity-0 group-hover:opacity-100 transition-opacity flex space-x-1">
                    {onManageDependencies && canManageDependencies && (
                        <button
                            onClick={(e) => { e.stopPropagation(); onManageDependencies(task); }}
                            className="p-1.5 hover:bg-blue-50 rounded-lg text-blue-600 transition-colors"
                            title="管理任务依赖"
                        >
                            <GitBranch size={14} />
                        </button>
                    )}
                    {/* ... 编辑和删除按钮 ... */}
                </div>
            )}

            {/* 前置任务未完成提示 */}
            {hasIncompletePredecessors && (
                <div className="mt-2 pt-2 border-t border-dashed border-amber-200">
                    <p className="text-[10px] text-amber-600 flex items-center gap-1">
                        ⚠️ 有 {dependencyCount.predecessors} 个未完成的前置任务，无法完成
                    </p>
                </div>
            )}

            {/* 待分配标签 */}
            {task.pending_reassign && (
                <div className="absolute top-2 right-2">
                    <span className="text-[10px] px-2 py-0.5 bg-red-100 text-red-600 rounded-full">
                        待分配
                    </span>
                </div>
            )}
        </div>
    );
};

export default TaskCard;