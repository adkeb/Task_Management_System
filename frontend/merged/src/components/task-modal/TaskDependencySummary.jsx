import featureFlags from '../../constants/featureFlags';

const TaskDependencySummary = ({
    predecessors,
    successors,
    onManageDependencies,
    canManageDependencies
}) => {
    if (!featureFlags.enableDependency || (predecessors.length === 0 && successors.length === 0)) {
        return null;
    }

    return (
        <div className="border rounded-xl p-3 bg-gray-50">
            <div className="flex justify-between items-center mb-2">
                <span className="text-xs font-bold text-gray-600">任务依赖关系</span>
                {onManageDependencies && canManageDependencies && (
                    <button onClick={onManageDependencies} className="text-xs text-blue-600 hover:underline">
                        管理依赖
                    </button>
                )}
            </div>
            {predecessors.length > 0 && (
                <div className="mb-1">
                    <span className="text-xs text-amber-600 font-medium">前置任务 ({predecessors.length})：</span>
                    {predecessors.map(predecessor => (
                        <div key={predecessor.id} className="text-xs ml-2 text-gray-600">
                            #{predecessor.id} {predecessor.title} {predecessor.status === 'done' ? '✓' : '(未完成)'}
                        </div>
                    ))}
                </div>
            )}
            {successors.length > 0 && (
                <div>
                    <span className="text-xs text-blue-600 font-medium">后继任务 ({successors.length})：</span>
                    {successors.map(successor => (
                        <div key={successor.id} className="text-xs ml-2 text-gray-600">
                            #{successor.id} {successor.title}
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
};

export default TaskDependencySummary;
