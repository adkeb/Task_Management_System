import dayjs from 'dayjs';
import utc from 'dayjs/plugin/utc';
import relativeTime from 'dayjs/plugin/relativeTime';
dayjs.extend(relativeTime);
dayjs.locale('zh-cn');
dayjs.extend(utc);

export const formatRelativeTime = (date) => {
    if (!date) return '未知时间';
    // 1. 强制按 UTC 解析 2. 转为本地时区 3. 计算相对时间
    return dayjs.utc(date).local().fromNow();
};

export const formatFullTime = (date) => {
    // 如果 date 为空、null 或 undefined，直接返回“未设置”
    if (!date || date === "") return '未设置';

    const d = dayjs.utc(date).local();
    // 如果传入的是乱码或者格式完全不对，dayjs 也会判定为无效
    if (!d.isValid()) return '未设置';

    return d.format('YYYY-MM-DD HH:mm');
};

// 格式化星期 + 时间
export const formatDeadlineWithWeek = (deadline) => {
    if (!deadline) return ''
    const date = dayjs(deadline)
    const now = dayjs()

    // 星期中文
    const weekMap = ['日', '一', '二', '三', '四', '五', '六']
    const week = weekMap[date.day()]

    // 计算相差周数（以周一为一周起点）
    const weekDiff = date.diff(now.startOf('week'), 'week')

    let weekText = ''
    if (weekDiff === -1) weekText = `上周${week}`
    else if (weekDiff === 0) weekText = `本周${week}`
    else if (weekDiff === 1) weekText = `下周${week}`
    else weekText = `星期${week}`

    // 拼接时间
    const timeText = date.format('MM/DD HH:mm')
    return `${weekText} ${timeText}`
}
