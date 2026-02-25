import { Result } from '@/request/Result'
import { get, post, del, put } from '@/request/index'
import { type Ref } from 'vue'

import useStore from '@/stores'

// 修复prefix构建，确保正确使用baseURL
const getPrefix = () => {
  const { user } = useStore()
  return `model/workspace/${user.getWorkspaceId()}`
}

/**
 * 获取所有模型提供者
 */
const getProviders: (loading?: Ref<boolean>) => Promise<Result<any[]>> = (loading) => {
  const url = `model/provider`
  return get(url, undefined, loading)
}

/**
 * 获取模型类型列表
 */
const getModelTypes: (
  params?: { provider?: string },
  loading?: Ref<boolean>
) => Promise<Result<any[]>> = (params, loading) => {
  const url = `model/provider/model_type_list`
  return get(url, params, loading)
}

/**
 * 获取提供者的模型列表
 */
const getProviderModelList: (
  params: { provider: string; model_type?: string },
  loading?: Ref<boolean>
) => Promise<Result<any[]>> = (params, loading) => {
  const url = `model/provider/model_list`
  return get(url, params, loading)
}

/**
 * 获取模型参数表单
 */
const getModelParamsForm: (
  params: { provider: string; model_type: string; model_name: string },
  loading?: Ref<boolean>
) => Promise<Result<any>> = (params, loading) => {
  const url = `model/provider/model_params_form`
  return get(url, params, loading)
}

/** 获取 One-API 配置（API Key 仅返回是否已配置） */
const getOneApiConfig: (loading?: Ref<boolean>) => Promise<Result<{ base_url: string; api_key_configured: boolean }>> = (loading) => {
  const url = `model/provider/oneapi/config`
  return get(url, undefined, loading)
}

/** 保存 One-API 配置（base_url 必填，api_key 选填，留空则保持原配置） */
const putOneApiConfig: (
  body: { base_url: string; api_key?: string },
  loading?: Ref<boolean>
) => Promise<Result<{ base_url: string; api_key_configured: boolean }>> = (body, loading) => {
  const url = `model/provider/oneapi/config`
  return put(url, body, undefined, loading)
}

/** 测试 One-API 连接 */
const testOneApiConnection: (
  body?: { base_url?: string; api_key?: string },
  loading?: Ref<boolean>
) => Promise<Result<{ ok: boolean; message: string }>> = (body, loading) => {
  const url = `model/provider/oneapi/test`
  return post(url, body ?? {}, undefined, loading)
}

export default {
  getProviders,
  getModelTypes,
  getProviderModelList,
  getModelParamsForm,
  getOneApiConfig,
  putOneApiConfig,
  testOneApiConnection,
}
