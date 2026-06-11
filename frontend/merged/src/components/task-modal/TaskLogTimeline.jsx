import { Clock } from 'lucide-react';

import { LOG_TYPE_DISPLAY } from '../../constants/index';
import { formatFullTime } from '../../utils/time';

const TaskLogTimeline = ({ logs, isLoading, error }) => (
    <div className="border-t border-gray-100 pt-4 mt-2">
        <h4 className="text-sm font-bold text-gray-500 mb-3 flex items-center gap-1">
            <Clock size={14} />
            操作日志
        </h4>

        {isLoading && (
            <p className="text-sm text-gray-400 py-4 text-center">加载中...</p>
        )}

        {error && (
            <p className="text-sm text-red-500 bg-red-50 rounded-lg px-3 py-2">{error}</p>
        )}

        {!isLoading && !error && logs.length === 0 && (
            <p className="text-sm text-gray-400 py-4 text-center">暂无操作记录</p>
        )}

        {!isLoading && !error && logs.length > 0 && (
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
);

export default TaskLogTimeline;
