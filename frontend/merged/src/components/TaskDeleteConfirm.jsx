import React from 'react';

const TaskDeleteConfirm = ({ isOpen, onClose, task, onDelete }) => {
    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl p-6 max-w-md w-full shadow-xl">
                <h3 className="text-xl font-bold mb-4">确认删除任务</h3>
                <p className="text-gray-600 mb-2">
                    确定要删除任务 <span className="font-bold">"{task?.title}"</span> 吗？
                </p>
                <p className="text-sm text-amber-600 bg-amber-50 p-2 rounded-lg mb-4">
                    如果此任务被其他任务依赖，删除后将自动重组依赖关系。
                </p>
                <div className="flex justify-end gap-3">
                    <button onClick={onClose} className="px-4 py-2 bg-gray-100 rounded-lg hover:bg-gray-200">
                        取消
                    </button>
                    <button onClick={() => onDelete(false)} className="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600">
                        普通删除
                    </button>
                    <button onClick={() => onDelete(true)} className="px-4 py-2 bg-red-700 text-white rounded-lg hover:bg-red-800">
                        级联删除
                    </button>
                </div>
            </div>
        </div>
    );
};

export default TaskDeleteConfirm;
