import {Result} from '@/request/Result'
import {get, post} from '@/request/index'
import type {LoginRequest} from '@/api/type/login'
import type {Ref} from 'vue'

/**
 * 登录
 */
const login: (request: LoginRequest, loading?: Ref<boolean>) => Promise<Result<any>> = (
  request,
  loading,
) => {
  return post('/user/login', request, undefined, loading)
}

/**
 * 登出
 */
const logout: (loading?: Ref<boolean>) => Promise<Result<boolean>> = (loading) => {
  return post('/user/logout', undefined, undefined, loading)
}

/**
 * 获取验证码（后端已实现 /user/captcha）
 */
const getCaptcha: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  return get('/user/captcha', undefined, loading)
}

export {
  login,
  logout,
  getCaptcha,
}
