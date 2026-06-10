/** 注册约束常量 */
export const AUTH_CONFIG = {
    USER_MIN: 4,
    USER_MAX: 20,
    PWD_MIN: 6,
    PWD_MAX: 64
};

/** 接口响应状态码 */
export const HTTP_STATUS = {
    CREATED: 201,
    BAD_REQUEST: 400,
    UNAUTHORIZED: 401,
    FORBIDDEN: 403,
    NOT_FOUND: 404,
    CONFLICT: 409, // 用户名已存在
    SERVER_ERROR: 500
};

export const PAGE_CONFIG = {
    START_INDEX: 1,
    PAGE_SIZE: 6
};