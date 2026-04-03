import React from 'react';
import { CheckCircle, AlertCircle, Trash2, ArrowRight } from 'lucide-react';

const StatusModal = ({
    isOpen,
    onClose,
    onConfirm,
    title,
    content,
    type = 'success', // success, error, warning
    buttonText = '确定',
    showCancel = false,
    cancelText = '取消'
}) => {
    if (!isOpen) return null;

    // 根据类型选择图标颜色
    const iconConfig = {
        success: { icon: <CheckCircle size={40} />, color: 'bg-green-100 text-green-600' },
        error: { icon: <AlertCircle size={40} />, color: 'bg-red-100 text-red-600' },
        danger: { icon: <Trash2 size={40} />, color: 'bg-red-100 text-red-600' }, // 用于删除
        warning: { icon: <AlertCircle size={40} />, color: 'bg-orange-100 text-orange-600' }
    };

    const currentConfig = iconConfig[type] || iconConfig.success;

    return (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/40 backdrop-blur-md animate-in fade-in duration-300">
            <div className="bg-white rounded-3xl p-8 shadow-2xl max-w-sm w-full text-center animate-in zoom-in-95 duration-300 border border-gray-100">
                <div className={`w-20 h-20 ${currentConfig.color} rounded-full flex items-center justify-center mx-auto mb-6`}>
                    {currentConfig.icon}
                </div>

                <h3 className="text-2xl font-black text-gray-800 mb-2">{title}</h3>
                <p className="text-gray-500 mb-8 leading-relaxed text-sm">{content}</p>

                <div className="flex space-x-3">
                    {/* 如果需要显示取消按钮 */}
                    {showCancel && (
                        <button
                            onClick={onClose}
                            className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-600 py-4 rounded-2xl font-bold transition-all active:scale-95"
                        >
                            {cancelText}
                        </button>
                    )}

                    <button
                        onClick={onConfirm || onClose}
                        className={`flex-1 text-white py-4 rounded-2xl font-bold shadow-xl transition-all active:scale-95
              ${type === 'danger' ? 'bg-red-500 hover:bg-red-600 shadow-red-100' : 'bg-blue-600 hover:bg-blue-700 shadow-blue-100'}
            `}
                    >
                        {buttonText}
                    </button>
                </div>
            </div>
        </div>
    );
};

export default StatusModal;