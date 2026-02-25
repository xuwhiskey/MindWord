import { Result } from '@/request/Result'
import { get, post } from '@/request/index'
import type { Ref } from 'vue'

/**
 * 获取当前设备指纹
 * @param loading 加载状态
 */
const getDeviceId: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  return get('/license/device-id', undefined, loading)
}

/**
 * 激活授权码
 * @param license_key 授权码字符串
 * @param loading 加载状态
 */
const activateLicense: (license_key: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  license_key,
  loading,
) => {
  return post('/license/activate', { license_key }, undefined, loading)
}

/**
 * 获取授权状态
 * @param loading 加载状态
 */
const getLicenseStatus: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  return get('/license/status', undefined, loading)
}

export { getDeviceId, activateLicense, getLicenseStatus }
