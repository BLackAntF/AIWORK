/**
 * 检测历史接口
 */
import { request } from './request'

/** 获取检测历史列表（分页） */
export function getHistoryList(params) {
  const data = { ...(params || {}) }
  // #ifdef MP
  // 小程序不允许加载 HTTP 图片，列表缩略图改由后端内嵌 base64
  data.embed_image = '1'
  // #endif
  return request({ url: '/history', data })
}

/** 获取当前用户检测统计（累计检测 / 检出病害 / 健康叶片） */
export function getHistoryStats() {
  return request({ url: '/history/stats' })
}

/** 获取检测历史详情 */
export function getHistoryDetail(id) {
  const data = {}
  // #ifdef MP
  // 小程序不允许加载 HTTP 图片，改由后端内嵌 base64
  data.embed_image = '1'
  // #endif
  return request({ url: `/history/${id}`, data })
}

/** 基于历史原图重新检测并生成新记录 */
export function redetectHistory(id) {
  return request({ url: `/history/${id}/redetect`, method: 'POST' })
}

/** 删除检测历史记录 */
export function deleteHistory(id) {
  return request({ url: `/history/${id}`, method: 'DELETE' })
}

/** 提交检测样本反馈（增量数据池） */
export function submitSampleFeedback(data) {
  return request({ url: '/sample-pool', method: 'POST', data })
}

/** 获取本人样本反馈及审核状态 */
export function getMySamples(params) {
  return request({ url: '/sample-pool', data: params })
}
