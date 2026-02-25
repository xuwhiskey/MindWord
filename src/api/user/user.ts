import { Result } from '@/request/Result'
import { get, post } from '@/request/index'
import type { User, ResetPasswordRequest, CheckCodeRequest } from '@/api/type/user'
import type { Ref } from 'vue'
import * as LoginApi from '@/api/user/login'
/**
 * 获取用户基本信息
 * @param loading 接口加载器
 * @returns 用户基本信息
 */
const getUserProfile: (loading?: Ref<boolean>) => Promise<Result<User>> = (loading) => {
  return get('/user/profile', undefined, loading)
}

/**
 * 获取profile
 */
const getProfile: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  return get('/user/profile', undefined, loading)
}

/**
 * 获取全部用户
 */
const getUserList: (loading?: Ref<boolean>) => Promise<Result<Record<string, any>[]>> = (
  loading,
) => {
  return get('/user/list', undefined, loading)
}

/**
 * 获取全部用户
 */
const getAllMemberList: (arg: string, loading?: Ref<boolean>) => Promise<Result<Record<string, any>[]>> = (
  arg,
  loading,
) => {
  return get('/user/list', undefined, loading)
}

/**
 * 校验验证码
 * @param request 请求对象
 * @param loading 接口加载器
 * @returns
 */
const checkCode: (request: CheckCodeRequest, loading?: Ref<boolean>) => Promise<Result<boolean>> = (
  request,
  loading,
) => {
  return post('/user/check-code', request, undefined, loading)
}

/**
 * 发送邮件
 * @param email  邮件地址
 * @param loading 接口加载器
 * @returns
 */
const sendEmit: (
  email: string,
  type: 'register' | 'reset_password',
  loading?: Ref<boolean>,
) => Promise<Result<boolean>> = (email, type, loading) => {
  return post('/user/send-email', { email, type }, undefined, loading)
}

/**
 * 重置密码
 * @param request 重置密码请求参数
 * @param loading 接口加载器
 * @returns
 */
const postResetPassword: (
  request: ResetPasswordRequest,
  loading?: Ref<boolean>,
) => Promise<Result<boolean>> = (request, loading) => {
  return post('/user/reset-password', request, undefined, loading)
}

/**
 * 重置密码
 * @param request 重置密码请求参数
 * @param loading 接口加载器
 * @returns
 */
const resetCurrentPassword: (
  request: ResetPasswordRequest,
  loading?: Ref<boolean>,
) => Promise<Result<boolean>> = (request, loading) => {
  return post('/user/reset-password', request, undefined, loading)
}

/**
 * 用户注册
 * @param request 注册请求参数
 * @param loading 接口加载器
 * @returns
 */
const register: (request: any, loading?: Ref<boolean>) => Promise<Result<any>> = (
  request,
  loading
) => {
  return post('/user/register', request, undefined, loading)
}

/**
 * 重建用户数据库：确保工作空间、RBAC 表及默认管理员存在；force_rebuild 时重置 admin 密码为 admin
 */
const rebuildUserDatabase: (
  force_rebuild?: boolean,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (force_rebuild = false, loading) => {
  return post(
    `/user/rebuild-database?force_rebuild=${force_rebuild}`,
    {},
    undefined,
    loading,
  )
}

/**
 * 全部重建 SQL 数据库：清空应用、知识库、工具、模型、用户等所有数据，重新建表并创建默认管理员 admin/admin
 */
const rebuildFullDatabase: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  return post('/user/rebuild-full-database', {}, undefined, loading)
}

export {
  getUserProfile,
  getProfile,
  getUserList,
  getAllMemberList,
  postResetPassword,
  checkCode,
  sendEmit,
  resetCurrentPassword,
  register,
  rebuildUserDatabase,
  rebuildFullDatabase,
}
