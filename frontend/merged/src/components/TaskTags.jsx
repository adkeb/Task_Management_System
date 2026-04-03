import React from 'react';
import { TAG_CONFIG } from '../constants/index';

// // 优先级标签组件
// export const PriorityTag = ({ priority }) => {
//     const map = {
//         high: "bg-red-100 text-red-700 border-red-200",
//         medium: "bg-amber-100 text-amber-700 border-amber-200",
//         low: "bg-emerald-100 text-emerald-700 border-emerald-200"
//     };
//     return (
//         <span className={`px-2 py-0.5 rounded text-xs font-bold border ${map[priority] || map.low}`}>
//             {priority.toUpperCase()}
//         </span>
//     );
// };

// // 状态标签组件
// export const StatusTag = ({ status }) => {
//     const map = {
//         pending: { color: "bg-amber-400", text: "待处理" },
//         in_progress: { color: "bg-blue-500", text: "进行中" },
//         done: { color: "bg-emerald-500", text: "已完成" }
//     };

//     const current = map[status] || map.pending;

//     return (
//         <div className="flex items-center space-x-2">
//             <span className={`w-2 h-2 rounded-full ${current.color} shadow-sm`}></span>
//             <span className="text-gray-600 font-medium text-sm">{current.text}</span>
//         </div>
//     );
// };
// 优先级标签
export const PriorityTag = ({ priority }) => {
    const map = {
        high: "bg-red-50 text-red-600 border-red-200",
        medium: "bg-amber-50 text-amber-600 border-amber-200",
        low: "bg-emerald-50 text-emerald-600 border-emerald-200"
    };
    return (
        <span className={`px-2 py-0.5 rounded-md text-[10px] font-black border tracking-wider uppercase ${map[priority] || map.low}`}>
            {priority}
        </span>
    );
};

// 状态标签
export const StatusTag = ({ status }) => {
    const map = {
        pending: { ring: "ring-amber-400", bg: "bg-amber-400", text: "待处理" },
        in_progress: { ring: "ring-blue-400", bg: "bg-blue-500", text: "进行中" },
        done: { ring: "ring-emerald-400", bg: "bg-emerald-500", text: "已完成" }
    };

    const current = map[status] || map.pending;

    return (
        <div className="flex items-center space-x-1.5 py-1">
            {/* 使用 ring 属性制造一种“光晕感”，比纯色点更有层次 */}
            <span className={`w-1.5 h-1.5 rounded-full ${current.bg} ring-2 ring-offset-1 ${current.ring} opacity-80`}></span>
            <span className="text-gray-500 font-bold text-xs">{current.text}</span>
        </div>
    );
};

// 任务标签组件
export const TaskTag = ({ tag, isSelected, onClick }) => {
    // 处理“无标签”的特殊显示
    const isNone = !tag || !tag.id;
    const name = isNone ? TAG_CONFIG.DEFAULT_NAME : tag.name;
    const color = isNone ? TAG_CONFIG.DEFAULT_COLOR : tag.color;

    return (
        <button
            type="button"
            onClick={onClick}
            className={`px-3 py-1.5 rounded-full text-xs font-bold border transition-all flex items-center gap-2
                ${isSelected
                    ? 'ring-2 ring-offset-2 scale-105 shadow-sm'
                    : 'hover:bg-gray-50 opacity-70 hover:opacity-100'
                }`}
            style={{
                backgroundColor: isSelected ? `${color}20` : 'transparent',
                color: color,
                borderColor: isSelected ? color : `${color}40`,
                ringColor: color
            }}
        >
            <span
                className="w-2 h-2 rounded-full"
                style={{ backgroundColor: color }}
            ></span>
            {name}
        </button>
    );
};