import { useCallback, useState } from 'react';

import {
    addTeamTaskDependency,
    checkTeamTaskCircularDependency,
    getTeamTaskDependencies,
    removeTeamTaskDependency
} from '../api/teams';

export const useTeamTaskDependencies = (teamId, setPageNotice) => {
    const [dependencyModalTask, setDependencyModalTask] = useState(null);
    const [showDependencyManager, setShowDependencyManager] = useState(false);
    const [taskDependencies, setTaskDependencies] = useState({ predecessors: [], successors: [] });

    const loadDependencies = useCallback(async (taskId) => {
        try {
            const deps = await getTeamTaskDependencies(teamId, taskId);
            setTaskDependencies(deps);
            return deps;
        } catch (error) {
            console.error('加载依赖失败:', error);
            return { predecessors: [], successors: [] };
        }
    }, [teamId]);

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
        } catch (error) {
            setPageNotice({ type: 'error', text: error.data?.error || error.message || '添加依赖失败' });
            return false;
        }
    };

    const handleRemoveDependency = async (taskId, dependsOnId) => {
        try {
            await removeTeamTaskDependency(teamId, taskId, dependsOnId);
            setPageNotice({ type: 'success', text: '依赖关系已移除' });
            await loadDependencies(taskId);
            return true;
        } catch (error) {
            setPageNotice({ type: 'error', text: error.data?.error || error.message || '移除依赖失败' });
            return false;
        }
    };

    const handleManageDependencies = async (task) => {
        setDependencyModalTask(task);
        await loadDependencies(task.id);
        setShowDependencyManager(true);
    };

    return {
        dependencyModalTask,
        showDependencyManager,
        setShowDependencyManager,
        taskDependencies,
        loadDependencies,
        handleAddDependency,
        handleRemoveDependency,
        handleManageDependencies
    };
};
