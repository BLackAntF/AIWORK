/**
 * 请求封装
 * 基于后端响应规范：成功 code=0，业务错误 code=401/400 等（HTTP 状态码均为 200）
 * 功能：Token 自动注入、401 自动跳登录、错误提示
 */
import { handleTokenExpired } from '@/utils/error'
import { isAuthEndpoint } from '@/utils/authPolicy'

// API 基地址：H5 通过 vite 代理转发（相对路径 /api），App 端使用环境变量配置
// #ifdef H5
const BASE_URL = '/api'
// #endif
// #ifndef H5
const BASE_URL = import.meta.env.VITE_API_BASE_URL
// #endif

export { BASE_URL }

// Token 在本地存储的 key
const TOKEN_KEY = 'token'

/**
 * 构造请求头（注入 Token）
 */
function buildHeader(customHeader = {}) {
  const token = uni.getStorageSync(TOKEN_KEY)
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...customHeader
  }
}

export { buildHeader }

/**
 * 处理业务响应（code 判断）
 */
function handleBusinessResponse(resData, resolve, reject, options) {
  // 成功码 code=0（注意：不是 200）
  if (resData.code === 0) {
    resolve(resData.data)
    return
  }
  // 登录/注册失败的 401 是账号密码或校验错误，不是 Token 过期
  if (resData.code === 401 && isAuthEndpoint(options.url)) {
    const msg = resData.message || '用户名或密码错误'
    if (!options.silent) {
      uni.showToast({ title: msg, icon: 'none' })
    }
    reject(new Error(msg))
    return
  }
  // Token 失效
  if (resData.code === 401) {
    handleTokenExpired()
    reject(new Error(resData.message || '登录已过期'))
    return
  }
  // 其他业务错误
  const msg = resData.message || '请求失败'
  if (!options.silent) {
    uni.showToast({ title: msg, icon: 'none' })
  }
  reject(new Error(msg))
}

/**
 * 通用请求
 * @param {Object} options - { url, method, data, header, silent }
 * @returns {Promise}
 */
export function request(options) {
  return new Promise((resolve, reject) => {
    uni.request({
      url: BASE_URL + options.url,
      method: options.method || 'GET',
      data: options.data,
      header: buildHeader(options.header),
      success: (res) => {
        // HTTP 状态码异常
        if (res.statusCode < 200 || res.statusCode >= 300) {
          const msg = `网络错误 ${res.statusCode}`
          if (!options.silent) {
            uni.showToast({ title: msg, icon: 'none' })
          }
          reject(new Error(msg))
          return
        }
        handleBusinessResponse(res.data, resolve, reject, options)
      },
      fail: (err) => {
        if (!options.silent) {
          uni.showToast({ title: '网络错误，请检查网络', icon: 'none' })
        }
        reject(err)
      }
    })
  })
}
