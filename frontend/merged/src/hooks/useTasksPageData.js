import { useCallback, useEffect, useState } from 'react';

import { fetchMeApi } from '../api/auth';
import { PAGE_CONFIG } from '../api/const';
import { getTagsApi } from '../api/tags';
import { getTasksApi } from '../api/tasks';
import { getAssignedTeamTasksApi } from '../api/teams';
import { getUserProfileApi } from '../api/users';

const getSortWeight = (task, sortBy) => {
    if (sortBy === 'priority') {
        return { high: 3, medium: 2, low: 1 }[task.priority] || 0;
    }
    if (sortBy === 'status') {
        return { in_progress: 3, pending: 2, done: 1 }[task.status] || 0;
    }
    if (sortBy === 'deadline') {
        return task.deadline ? new Date(task.deadline).getTime() : null;
    }
    return task.created_at ? new Date(task.created_at).getTime() : 0;
};

const buildMergedTaskList = async (queryConfig) => {
    const personalParams = { ...queryConfig };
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
        personalRaw = [
            ...personalRaw,
            ...restPages.flatMap(response => response?.items || [])
        ];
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
        mergedTasks = queryConfig.tag_id === 0
            ? mergedTasks.filter(task => !task.tag_id)
            : mergedTasks.filter(task => task.tag_id === queryConfig.tag_id);
    }

    return mergedTasks.sort((a, b) => {
        const aVal = getSortWeight(a, queryConfig.sort_by);
        const bVal = getSortWeight(b, queryConfig.sort_by);
        if (aVal === null && bVal === null) return 0;
        if (aVal === null) return 1;
        if (bVal === null) return -1;
        return queryConfig.order === 'asc' ? aVal - bVal : bVal - aVal;
    });
};

export const useTasksPageData = (navigate) => {
    const [userInfo, setUserInfo] = useState(null);
    const [userProfile, setUserProfile] = useState(null);
    const [taskList, setTaskList] = useState([]);
    const [tags, setTags] = useState([]);
    const [currentPage, setCurrentPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [isLoading, setIsLoading] = useState(false);
    const [direction, setDirection] = useState(1);
    const [pageSize, setPageSize] = useState(PAGE_CONFIG.PAGE_SIZE);
    const [queryConfig, setQueryConfig] = useState({
        tag_id: null,
        sort_by: 'created_at',
        order: 'desc',
    });

    const fetchTasks = useCallback(async () => {
        setIsLoading(true);
        try {
            const mergedTasks = await buildMergedTaskList(queryConfig);
            const pages = Math.max(1, Math.ceil(mergedTasks.length / pageSize));
            const safePage = Math.min(currentPage, pages);
            const start = (safePage - 1) * pageSize;

            if (safePage !== currentPage) {
                setCurrentPage(safePage);
            }
            setTaskList(mergedTasks.slice(start, start + pageSize));
            setTotalPages(pages);
        } catch (error) {
            console.error('加载失败', error);
        } finally {
            setIsLoading(false);
        }
    }, [currentPage, pageSize, queryConfig]);

    useEffect(() => {
        setCurrentPage(1);
    }, [queryConfig]);

    useEffect(() => {
        fetchTasks();
    }, [fetchTasks]);

    useEffect(() => {
        const initProfile = async () => {
            try {
                setUserProfile(await getUserProfileApi());
            } catch (error) {
                console.error('加载用户信息失败', error);
            }
        };
        initProfile();
    }, []);

    useEffect(() => {
        const calculatePageSize = () => {
            const width = window.innerWidth;
            const height = window.innerHeight;
            const cols = width >= 1024 ? 3 : width >= 768 ? 2 : 1;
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
            if (!localStorage.getItem('user')) {
                navigate('/login');
                return;
            }

            try {
                setUserInfo(await fetchMeApi());
                setTags(await getTagsApi() || []);
            } catch (error) {
                console.error('身份验证失败:', error);
                navigate('/login');
            }
        };

        initSession();
    }, [navigate]);

    return {
        userInfo,
        userProfile,
        taskList,
        setTaskList,
        tags,
        currentPage,
        setCurrentPage,
        totalPages,
        isLoading,
        queryConfig,
        setQueryConfig,
        direction,
        setDirection,
        fetchTasks
    };
};
