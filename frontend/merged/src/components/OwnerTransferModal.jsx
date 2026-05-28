// /frontend/merged/src/components/OwnerTransferModal.jsx
import React, { useState, useEffect } from 'react';
import { X, Crown, LogOut, AlertTriangle, Shield, Star } from 'lucide-react';

const OwnerTransferModal = ({
    isOpen,
    onClose,
    members,
    deputyOwnerId,
    onTransfer,
    onLeaveWithoutSuccessor,
    currentUserName,
    currentUserId
}) => {
    const [selectedSuccessor, setSelectedSuccessor] = useState('');
    const [mode, setMode] = useState('transfer'); // 'transfer' or 'leave'
    const [confirmText, setConfirmText] = useState('');

    if (!isOpen) return null;

    const handleConfirm = () => {
        if (mode === 'transfer' && selectedSuccessor) {
            onTransfer(Number(selectedSuccessor));
        } else if (mode === 'leave') {
            onLeaveWithoutSuccessor();
        }
    };

    const canConfirm = mode === 'transfer' 
        ? selectedSuccessor && confirmText === '确认转让'
        : confirmText === '确认离开';

    const admins = members.filter(m => m.role === 'admin');
    const otherMembers = members.filter(m => m.role === 'member');
    
    // 找出副 Owner
    const deputyOwner = members.find(m => m.id === deputyOwnerId);

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl w-full max-w-md overflow-hidden">
                <div className="px-6 py-4 bg-gradient-to-r from-amber-50 to-orange-50 border-b border-amber-100 flex justify-between items-center">
                    <div className="flex items-center gap-2">
                        <Crown size={20} className="text-amber-600" />
                        <h3 className="font-bold text-gray-800">团队所有权转移</h3>
                    </div>
                    <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
                        <X size={20} />
                    </button>
                </div>

                <div className="p-6">
                    {/* 模式选择 */}
                    <div className="flex gap-3 mb-6">
                        <button
                            onClick={() => setMode('transfer')}
                            className={`flex-1 py-2 px-3 rounded-lg font-medium transition-all ${
                                mode === 'transfer'
                                    ? 'bg-amber-600 text-white shadow-md'
                                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                            }`}
                        >
                            <Star size={16} className="inline mr-1" />
                            指定继任者
                        </button>
                        <button
                            onClick={() => setMode('leave')}
                            className={`flex-1 py-2 px-3 rounded-lg font-medium transition-all ${
                                mode === 'leave'
                                    ? 'bg-orange-600 text-white shadow-md'
                                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                            }`}
                        >
                            <LogOut size={16} className="inline mr-1" />
                            系统自动指定
                        </button>
                    </div>

                    {mode === 'transfer' ? (
                        <>
                            <div className="mb-4">
                                <label className="block text-sm font-semibold text-gray-700 mb-2">
                                    选择继任者
                                </label>
                                <select
                                    value={selectedSuccessor}
                                    onChange={(e) => setSelectedSuccessor(e.target.value)}
                                    className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-amber-500 outline-none"
                                >
                                    <option value="">请选择...</option>
                                    {deputyOwner && (
                                        <option value={deputyOwner.id} className="text-amber-600">
                                            {deputyOwner.nickname || deputyOwner.username} (副 Owner) ⭐
                                        </option>
                                    )}
                                    {admins.length > 0 && (
                                        <optgroup label="管理员">
                                            {admins.map(m => (
                                                <option key={m.id} value={m.id}>
                                                    {m.nickname || m.username} (Admin)
                                                    {deputyOwnerId === m.id && ' - 副 Owner'}
                                                </option>
                                            ))}
                                        </optgroup>
                                    )}
                                    {otherMembers.length > 0 && (
                                        <optgroup label="成员（将成为新 Admin）">
                                            {otherMembers.map(m => (
                                                <option key={m.id} value={m.id}>
                                                    {m.nickname || m.username} (Member)
                                                </option>
                                            ))}
                                        </optgroup>
                                    )}
                                </select>
                            </div>

                            <div className="bg-amber-50 rounded-lg p-3 mb-4 text-sm text-amber-700">
                                <AlertTriangle size={14} className="inline mr-1" />
                                继任规则：
                                <ul className="text-xs mt-1 list-disc list-inside text-amber-600">
                                    <li>指定继任者将直接成为新 Owner</li>
                                    <li>您将在转让后自动离开团队</li>
                                    <li>建议优先指定副 Owner 作为继任者</li>
                                </ul>
                            </div>
                        </>
                    ) : (
                        <>
                            <div className="bg-orange-50 rounded-lg p-4 mb-4">
                                <Shield size={24} className="text-orange-600 mx-auto mb-2" />
                                <p className="text-sm text-orange-700 text-center">
                                    系统将按以下优先级自动指定新 Owner：
                                </p>
                                <ol className="text-xs text-orange-600 mt-3 space-y-1 list-decimal list-inside">
                                    <li>副 Owner（如果已设置）</li>
                                    <li>任意 Admin（选择第一个）</li>
                                    <li>若无可用人员，团队将被冻结</li>
                                </ol>
                            </div>
                        </>
                    )}

                    {/* 副 Owner 提示 */}
                    {deputyOwner && mode === 'leave' && (
                        <div className="bg-green-50 rounded-lg p-2 mb-4 text-xs text-green-700">
                            <Star size={12} className="inline mr-1" />
                            当前副 Owner：{deputyOwner.nickname || deputyOwner.username}
                        </div>
                    )}

                    {/* 确认输入 */}
                    <div className="mt-4">
                        <label className="block text-sm font-semibold text-gray-700 mb-2">
                            请输入 <span className="text-amber-600">
                                {mode === 'transfer' ? '确认转让' : '确认离开'}
                            </span> 以确认
                        </label>
                        <input
                            type="text"
                            value={confirmText}
                            onChange={(e) => setConfirmText(e.target.value)}
                            placeholder={mode === 'transfer' ? '输入"确认转让"' : '输入"确认离开"'}
                            className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-amber-500 outline-none"
                            autoFocus
                        />
                    </div>
                </div>

                <div className="px-6 py-4 bg-gray-50 border-t flex justify-end gap-3">
                    <button
                        onClick={onClose}
                        className="px-4 py-2 bg-white border border-gray-200 text-gray-600 rounded-lg hover:bg-gray-100"
                    >
                        取消
                    </button>
                    <button
                        onClick={handleConfirm}
                        disabled={!canConfirm || (mode === 'transfer' && !selectedSuccessor)}
                        className={`px-5 py-2 rounded-lg font-bold transition-all ${
                            canConfirm
                                ? 'bg-amber-600 text-white hover:bg-amber-700'
                                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
                        }`}
                    >
                        {mode === 'transfer' ? '确认转让并离开' : '系统自动指定并离开'}
                    </button>
                </div>
            </div>
        </div>
    );
};

export default OwnerTransferModal;