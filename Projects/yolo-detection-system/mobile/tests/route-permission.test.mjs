import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const utilsDir = path.join(here, '..', 'src', 'utils')

async function loadUtil(filename) {
	const source = fs.readFileSync(path.join(utilsDir, filename), 'utf8')
	const url = `data:text/javascript;base64,${Buffer.from(source, 'utf8').toString('base64')}`
	return import(url)
}

const { resolveRouteId } = await loadUtil('routeParams.js')
const permissionUtil = await loadUtil('permission.js')
const { isPermissionDeniedError, isUserCancelledError, showPermissionModal } = permissionUtil
const { isAuthEndpoint } = await loadUtil('authPolicy.js')

test('resolveRouteId prefers onLoad options', () => {
	assert.equal(resolveRouteId({ id: '15' }), '15')
	assert.equal(resolveRouteId({ id: 63 }), '63')
	assert.equal(resolveRouteId({}), '')
})

test('resolveRouteId falls back to current page options', () => {
	globalThis.getCurrentPages = () => [{ options: { id: '42' } }]
	assert.equal(resolveRouteId(), '42')

	globalThis.getCurrentPages = () => [{ $page: { options: { id: '7' } } }]
	assert.equal(resolveRouteId({}), '7')

	delete globalThis.getCurrentPages
	assert.equal(resolveRouteId(), '')
})

test('permission error recognition', () => {
	assert.equal(isPermissionDeniedError({ errMsg: 'chooseImage:fail auth deny' }), true)
	assert.equal(isPermissionDeniedError({ errMsg: 'getLocation:fail permission denied' }), true)
	assert.equal(isPermissionDeniedError({ errMsg: 'chooseImage:fail cancel' }), false)
	assert.equal(isUserCancelledError({ errMsg: 'chooseImage:fail cancel' }), true)
	assert.equal(isUserCancelledError({ code: 11, errMsg: 'chooseImage:fail resultCode is wrong' }), true)
	assert.equal(isUserCancelledError({ errMsg: 'auth deny' }), false)
})

test('auth endpoint recognition', () => {
	assert.equal(isAuthEndpoint('/auth/login'), true)
	assert.equal(isAuthEndpoint('/auth/register'), true)
	assert.equal(isAuthEndpoint('/history/63'), false)
	assert.equal(isAuthEndpoint(''), false)
})

test('permission modal maps actions', async () => {
	const calls = []
	globalThis.uni = {
		openSetting: () => calls.push('openSetting'),
		showModal: (options) => {
			calls.push(options.confirmText)
			options.success({ confirm: true, cancel: false })
		}
	}
	assert.equal(await showPermissionModal(), 'settings')

	globalThis.uni.showModal = (options) => {
		calls.push(options.confirmText)
		options.success({ confirm: false, cancel: true })
	}
	assert.equal(await showPermissionModal(), 'retry')

	globalThis.uni.showModal = (options) => {
		calls.push(options.confirmText)
		options.fail()
	}
	assert.equal(await showPermissionModal(), 'dismiss')
	assert.deepEqual(calls, ['去设置', 'openSetting', '去设置', '去设置'])
	delete globalThis.uni
})
