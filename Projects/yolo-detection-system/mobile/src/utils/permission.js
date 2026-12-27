/**
 * 权限拒绝识别与系统设置跳转（App / 小程序兼容）。
 */

const PERMISSION_DENIED_PATTERN = /auth\s*deny|authorize\s*(no\s*response|deny)|permission\s*denied|no\s*permission|权限|拒绝/i
const USER_CANCEL_PATTERN = /cancel|取消|resultCode\s+is\s+wrong/i

/**
 * 判断 uni API 失败是否由权限拒绝导致。
 * @param {Error|{errMsg?: string}|string} error 失败对象
 * @returns {boolean}
 */
export function isPermissionDeniedError(error) {
	const message = typeof error === 'string' ? error : error?.errMsg || error?.message || ''
	return PERMISSION_DENIED_PATTERN.test(String(message))
}

/**
 * 判断用户是否主动取消选择/授权。
 * @param {Error|{errMsg?: string}|string} error 失败对象
 * @returns {boolean}
 */
export function isUserCancelledError(error) {
	const message = typeof error === 'string' ? error : error?.errMsg || error?.message || ''
	return USER_CANCEL_PATTERN.test(String(message))
}

/**
 * 打开当前应用的系统设置页。
 * App 标准基座可能没有 uni.openSetting，使用 Android Intent 兜底。
 * @returns {boolean} 是否成功发起跳转
 */
export function openAppSettings() {
	const runtime = globalThis.plus
	if (runtime?.android) return openAndroidAppSettings(runtime)
	if (typeof uni !== 'undefined' && typeof uni.openSetting === 'function') {
		uni.openSetting({})
		return true
	}
	return false
}

function openAndroidAppSettings(runtime) {
	try {
		const activity = runtime.android.runtimeMainActivity()
		const Intent = runtime.android.importClass('android.content.Intent')
		const Settings = runtime.android.importClass('android.provider.Settings')
		const Uri = runtime.android.importClass('android.net.Uri')
		const intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
		const uri = Uri.fromParts('package', activity.getPackageName(), null)
		intent.setData(uri)
		activity.startActivity(intent)
		return true
	} catch (error) {
		console.warn('[permission] open app settings failed', error)
		return false
	}
}

/**
 * 弹出权限说明框，并让用户选择“去设置”或“重试”。
 * @param {Object} config 弹窗文案
 * @returns {Promise<'settings'|'retry'|'dismiss'>}
 */
export function showPermissionModal(config = {}) {
	return new Promise((resolve) => {
		uni.showModal({
			title: config.title || '需要相关权限',
			content: config.content || '请在系统设置中开启所需权限后重试。',
			confirmText: config.confirmText || '去设置',
			cancelText: config.cancelText || '重试',
			success: ({ confirm, cancel }) => {
				if (confirm) {
					openAppSettings()
					resolve('settings')
				} else if (cancel) {
					resolve('retry')
				} else {
					resolve('dismiss')
				}
			},
			fail: () => resolve('dismiss')
		})
	})
}
