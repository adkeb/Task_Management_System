import { Clock } from 'lucide-react';

import { TAG_CONFIG, TASK_CONFIG } from '../../constants/index';
import { formatFullTime } from '../../utils/time';
import { PriorityTag, StatusTag, TaskTag } from '../TaskTags';

const TaskFieldEditor = ({
    task,
    setTask,
    allTags,
    teamMembers,
    isTeamTask,
    currentUserRole,
    renderAsInput,
    error,
    isShaking,
    onTitleChange
}) => (
    <div className="p-6 space-y-4">
        <div className="relative">
            <label className="text-xs font-bold uppercase text-gray-400">
                任务标题 {renderAsInput('title') && <span className="text-red-500">*</span>}
            </label>

            {renderAsInput('title') ? (
                <div className={isShaking ? 'animate-shake' : ''}>
                    <input
                        value={task.title}
                        onChange={onTitleChange}
                        className="w-full py-1 outline-none text-lg font-medium bg-transparent border-b-2 border-blue-500 focus:border-blue-700 transition-all duration-300"
                        placeholder="请输入任务标题"
                    />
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

        <div className="relative">
            <label className="block text-xs font-bold text-gray-400 uppercase mb-2">任务描述</label>
            {renderAsInput('description') ? (
                <>
                    <textarea
                        value={task.description || ''}
                        onChange={(event) => setTask({ ...task, description: event.target.value })}
                        rows="4"
                        maxLength={TASK_CONFIG.MAX_DESCRIPTION_LENGTH}
                        className="w-full px-4 py-2 border border-blue-100 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none resize-none bg-blue-50/20"
                        placeholder="描述一下这个任务..."
                    />
                    <span className="absolute bottom-2 right-2 text-[10px] text-gray-400">
                        {(task.description || '').length}/{TASK_CONFIG.MAX_DESCRIPTION_LENGTH}
                    </span>
                </>
            ) : (
                <p className="text-gray-700 bg-gray-50 p-3 rounded-lg min-h-[100px] text-sm leading-relaxed break-all">
                    {task.description || '暂无描述'}
                </p>
            )}
        </div>

        <div className="grid grid-cols-2 gap-6">
            <div>
                <label className="block text-xs font-bold text-gray-400 uppercase mb-2">状态</label>
                {renderAsInput('status') ? (
                    <select
                        value={task.status}
                        onChange={(event) => setTask({ ...task, status: event.target.value })}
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
                        onChange={(event) => setTask({ ...task, priority: event.target.value })}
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

        {isTeamTask && (
            <div className="pt-2 border-t border-gray-100">
                <label className="block text-xs font-bold text-gray-400 uppercase mb-2">任务执行人 (Assignee)</label>
                {renderAsInput('assignee') && (currentUserRole === 'admin' || currentUserRole === 'owner') ? (
                    <select
                        value={task.assignee_id || ''}
                        onChange={(event) => setTask({ ...task, assignee_id: event.target.value })}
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

        <div className="relative">
            <label className="block text-xs font-bold text-gray-400 uppercase mb-2">
                所属标签 {allTags.length >= TAG_CONFIG.MAX_COUNT && <span className="text-[10px] normal-case font-normal">(已达上限)</span>}
            </label>

            {renderAsInput('tag') ? (
                <div className="flex flex-wrap gap-2 p-3 bg-gray-50/50 rounded-xl border border-dashed border-gray-200">
                    <TaskTag
                        tag={null}
                        isSelected={!task.tag_id}
                        onClick={() => setTask({ ...task, tag_id: null })}
                    />

                    {allTags.map(tag => (
                        <TaskTag
                            key={tag.id}
                            tag={tag}
                            isSelected={task.tag_id === tag.id}
                            onClick={() => setTask({ ...task, tag_id: tag.id })}
                        />
                    ))}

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

        <div>
            <label className="block text-xs font-bold text-gray-400 uppercase mb-2">截止时间</label>
            {renderAsInput('deadline') ? (
                <input
                    type="datetime-local"
                    value={task.deadline ? task.deadline.slice(0, 16).replace(' ', 'T') : ''}
                    onChange={(event) => setTask({ ...task, deadline: event.target.value })}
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
);

export default TaskFieldEditor;
