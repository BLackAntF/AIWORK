/**
 * 统一读取页面路由参数。
 * App 端 onLoad(options) 最可靠；getCurrentPages() 仅作为下拉刷新等场景的兜底。
 * @param {Object} [options] uni-app 页面 onLoad 传入的参数
 * @returns {string} 路由 id；不存在时返回空字符串
 */
export function resolveRouteId(options) {
	const fromOnLoad = normalizeId(options)
	if (fromOnLoad) return fromOnLoad
	return resolveRouteIdFromPageStack()
}

function normalizeId(options) {
	const id = options?.id
	return id === undefined || id === null || id === '' ? '' : String(id)
}

function resolveRouteIdFromPageStack() {
	if (typeof getCurrentPages !== 'function') return ''
	const pages = getCurrentPages()
	const page = pages[pages.length - 1]
	const options = page?.options || page?.$page?.options
	return normalizeId(options)
}
