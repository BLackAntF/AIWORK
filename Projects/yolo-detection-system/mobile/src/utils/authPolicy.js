/**
 * 认证接口策略：登录/注册返回业务 401 时表示凭据或校验失败，
 * 不能按“登录态过期”处理。
 */

const AUTH_ENDPOINTS = ['/auth/login', '/auth/register']

/**
 * 判断请求地址是否为登录/注册等凭据类认证接口。
 * @param {string} [url] request 配置中的接口地址
 * @returns {boolean}
 */
export function isAuthEndpoint(url = '') {
	return AUTH_ENDPOINTS.some((endpoint) => String(url).startsWith(endpoint))
}
