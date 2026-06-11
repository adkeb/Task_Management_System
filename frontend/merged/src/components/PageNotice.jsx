const NOTICE_STYLES = {
    success: 'bg-emerald-50 text-emerald-700 border border-emerald-100',
    info: 'bg-blue-50 text-blue-700 border border-blue-100',
    warning: 'bg-orange-50 text-orange-700 border border-orange-100',
    error: 'bg-red-50 text-red-700 border border-red-100'
};

const PageNotice = ({ notice, onClose, className = '' }) => {
    if (!notice) return null;

    return (
        <div className={`rounded-lg p-3 mb-4 text-sm flex justify-between items-start ${NOTICE_STYLES[notice.type] || NOTICE_STYLES.error} ${className}`}>
            <span className="flex-1">{notice.text}</span>
            <button onClick={onClose} className="ml-4 text-gray-500 hover:text-gray-700">✕</button>
        </div>
    );
};

export default PageNotice;
