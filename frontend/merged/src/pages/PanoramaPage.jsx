import React, { useState, useEffect } from 'react';
import { getPanoramaTasksApi, getTaskDetailApi, getTaskStatsApi } from '../api/tasks';
import { TaskTag } from '../components/TaskTags';
import { ArrowLeft, BarChart2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { TAG_CONFIG } from '../constants/index';

const PanoramaPage = () => {
    const navigate = useNavigate();
    const [points, setPoints] = useState([]);
    const [selectedTask, setSelectedTask] = useState(null);
    const [stats, setStats] = useState(null);

    useEffect(() => {
        // 拉取点位和统计数据
        getPanoramaTasksApi().then(res => setPoints(res));
        getTaskStatsApi().then(res => setStats(res));
    }, []);

    const handlePointClick = async (id) => {
        const detail = await getTaskDetailApi(id);
        setSelectedTask(detail);
    };

    // 渲染统计小卡片组件
    const StatCard = ({ label, value, colorClass = "text-white" }) => (
        <div className="bg-white/5 backdrop-blur-md border border-white/10 p-3 rounded-2xl min-w-[100px]">
            <p className="text-[10px] text-gray-400 uppercase font-bold tracking-wider mb-1">{label}</p>
            <p className={`text-xl font-mono font-bold ${colorClass}`}>{value || 0}</p>
        </div>
    );

    return (
        <div className="flex h-screen bg-gray-950 text-white overflow-hidden">
            {/* 顶层悬浮 UI 层 */}
            <div className="w-80 h-full bg-gray-900/50 border-r border-white/10 p-6 flex flex-col space-y-4 overflow-y-auto">
                {/* 返回按钮 */}
                <button
                    onClick={() => navigate('/tasks')}
                    className="p-3 bg-white/10 hover:bg-white/20 backdrop-blur-md rounded-full transition-all border border-white/10"
                >
                    <ArrowLeft size={20} />
                </button>

                {/* 1. 核心概览 */}
                <div className="flex gap-2">
                    <StatCard label="总任务" value={stats?.total} />
                    <StatCard label="逾期" value={stats?.overdue} colorClass="text-red-400" />
                </div>

                {/* 2. 状态分布 (横向滚动或网格) */}
                <div className="bg-white/5 backdrop-blur-md border border-white/10 p-4 rounded-2xl">
                    <p className="text-[10px] text-blue-400 uppercase font-bold mb-3 flex items-center gap-2">
                        <span className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-pulse"></span>
                        状态分布
                    </p>
                    <div className="grid grid-cols-2 gap-4">
                        <div className="text-xs">
                            <span className="text-gray-500">待处理:</span>
                            <span className="ml-2 font-mono text-gray-200">{stats?.status?.pending || 0}</span>
                        </div>
                        <div className="text-xs">
                            <span className="text-gray-500">进行中:</span>
                            <span className="ml-2 font-mono text-gray-200">{stats?.status?.in_progress || 0}</span>
                        </div>
                        <div className="text-xs">
                            <span className="text-gray-500">已完成:</span>
                            <span className="ml-2 font-mono text-green-400">{stats?.status?.done || 0}</span>
                        </div>
                    </div>
                </div>

                {/* 3. 优先级分布 (简易进度条形式) */}
                <div className="bg-white/5 backdrop-blur-md border border-white/10 p-4 rounded-2xl">
                    <p className="text-[10px] text-purple-400 uppercase font-bold mb-3">优先级概览</p>
                    <div className="space-y-2">
                        {['high', 'medium', 'low'].map(p => (
                            <div key={p} className="flex items-center justify-between text-[11px]">
                                <span className="capitalize text-gray-400">{p}</span>
                                <div className="flex-1 mx-3 h-1 bg-gray-800 rounded-full overflow-hidden">
                                    <div
                                        className="h-full bg-purple-500/50"
                                        style={{ width: `${(stats?.priority?.[p] / stats?.total) * 100}%` }}
                                    ></div>
                                </div>
                                <span className="font-mono">{stats?.priority?.[p] || 0}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* 4. 热门标签 */}
                {stats?.tags && Object.keys(stats.tags).length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-2">
                        {Object.entries(stats.tags).slice(0, 5).map(([name, count]) => (
                            <span key={name} className="text-[9px] px-2 py-1 bg-blue-500/10 border border-blue-500/20 rounded-md text-blue-300">
                                {name} ({count})
                            </span>
                        ))}
                    </div>
                )}
            </div>


            {/* 左侧地图区 */}
            <div className="flex-1 relative p-12">
                <div className="absolute inset-0 grid grid-cols-3 grid-rows-3 opacity-10">
                    {[...Array(9)].map((_, i) => <div key={i} className="border border-blue-500/30"></div>)}
                </div>

                {/* 坐标轴说明 */}
                <div className="absolute left-6 top-1/2 -rotate-90 text-blue-400/50 font-bold tracking-widest text-xs">PRIORITY (H-M-L)</div>
                <div className="absolute bottom-6 left-1/2 -translate-x-1/2 text-blue-400/50 font-bold tracking-widest text-xs">STATUS (P-I-D)</div>

                {/* 渲染点位 */}
                {points.map(p => {
                    // 映射逻辑
                    const xMap = { pending: 15, in_progress: 50, done: 85 };
                    const yMap = { low: 85, medium: 50, high: 15 };
                    const centerX = xMap[p.s];
                    const centerY = yMap[p.p];

                    // 如果没有获取到坐标，跳过渲染防止报错
                    if (centerX === undefined || centerY === undefined) return null;
                    // 确定性抖动算法
                    const ox = (p.id % 12 - 6);
                    const oy = (p.id % 10 - 5);
                    return (
                        <button
                            key={p.id}
                            onClick={() => handlePointClick(p.id)}
                            className={`absolute w-4 h-4 rounded-full border-2 border-white/50 shadow-lg transition-all hover:scale-150
                ${selectedTask?.id === p.id ? 'ring-4 ring-blue-500 scale-125 z-20' : 'z-10'}`}
                            style={{
                                left: `${centerX + ox}%`,
                                top: `${centerY + oy}%`,
                                backgroundColor: p.c || TAG_CONFIG.DEFAULT_COLOR,
                            }}
                            title={`任务 ID: ${p.id}`}
                        />
                    );
                })}
            </div>

            {/* 右侧详情区 (仅查看任务) */}
            <div className="w-80 bg-gray-900 border-l border-white/10 p-6 flex flex-col">
                {selectedTask ? (
                    <div className="animate-in fade-in slide-in-from-right-4 duration-300">
                        <h2 className="text-xl font-bold mb-4">{selectedTask.title}</h2>
                        <div className="mb-6"><TaskTag tag={selectedTask.tag} /></div>
                        <p className="text-gray-400 text-sm leading-relaxed break-words whitespace-pre-wrap">
                            {selectedTask.description || "无详细描述"}
                        </p>
                        <div className="mt-auto space-y-2 text-[10px] text-gray-500 uppercase font-bold">
                            <div>截止日期: {selectedTask.deadline || "未设置"}</div>
                            <div>当前状态: {selectedTask.status}</div>
                            <div>优先级: {selectedTask.priority}</div>
                        </div>
                    </div>
                ) : (
                    <div className="h-full flex items-center justify-center text-gray-600 text-sm italic">点击地图上的点以查看详情</div>
                )}
            </div>
        </div>
    );
};

export default PanoramaPage;