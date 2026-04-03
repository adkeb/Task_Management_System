import request from './request';

/**
 * 获取所有标签列表
 */
export const getTagsApi = () => {
    return request({
        url: '/tags',
        method: 'get'
    });
};


/**
 * 创建新标签
 * @param {Object} data - { name, color }
 */
export const createTagApi = (data) => {
    return request({
        url: '/tags',
        method: 'post',
        data: data
    });
};

/**
 * 修改标签
 */
export const updateTagApi = (id, data) => {
    return request({
        url: `/tags/${id}`,
        method: 'put',
        data: data
    });
};

/**
 * 删除标签
 */
export const deleteTagApi = (id) => {
    return request({
        url: `/tags/${id}`,
        method: 'delete'
    });
};
