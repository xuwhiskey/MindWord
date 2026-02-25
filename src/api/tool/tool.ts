import { Result } from '@/request/Result'
import { get, post, del, put, exportFile, request } from '@/request/index'
import { type Ref } from 'vue'
import type { pageRequest } from '@/api/type/common'
import type { AddInternalToolParam, toolData } from '@/api/type/tool'

import useStore from '@/stores'

// 修复prefix构建，确保正确使用baseURL
const getPrefix = () => {
  const { user } = useStore()
  return `tool/workspace/${user.getWorkspaceId()}/tool`
}

/**
 * 工具列表带分页（无分页）
 * @params 参数 {folder_id: string}
 */
const getToolList: (
  data?: any,
  loading?: Ref<boolean>,
) => Promise<Result<{ tools: any[]; folders: any[] }>> = (data, loading) => {
  const url = getPrefix()
  console.log('🔍 getToolList调用URL:', url)
  console.log('🔍 完整URL应该:', request.defaults.baseURL + '/' + url)
  return get(url, data, loading)
}

/**
 * 工具列表带分页
 * @param 参数
 * param  {
 "folder_id": "string",
 "name": "string",
 "tool_type": "string",
 }
 */
const getToolListPage: (
  page: pageRequest,
  param?: any,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (page, param, loading) => {
  const url = `${getPrefix()}/${page.current_page}/${page.page_size}`
  console.log('🔍 getToolListPage调用URL:', url)
  console.log('🔍 完整URL应该:', request.defaults.baseURL + '/' + url)
  return get(url, param, loading)
}

/**
 * 创建工具
 * @param 参数
 */
const postTool: (data: toolData, loading?: Ref<boolean>) => Promise<Result<any>> = (
  data,
  loading,
) => {
  const url = getPrefix()
  return post(url, data, undefined, loading)
}

/**
 * 修改工具
 * @param 参数

 */
const putTool: (tool_id: string, data: toolData, loading?: Ref<boolean>) => Promise<Result<any>> = (
  tool_id,
  data,
  loading,
) => {
  const url = `${getPrefix()}/${tool_id}`
  return put(url, data, undefined, loading)
}

/**
 * 获取工具详情
 * @param tool_id 工具id
 * @param loading 加载器
 * @returns 函数详情
 */
const getToolById: (tool_id: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  tool_id,
  loading,
) => {
  const url = `${getPrefix()}/${tool_id}`
  return get(url, undefined, loading)
}

/**
 * 删除工具
 * @param 参数 tool_id
 */
const delTool: (tool_id: string, loading?: Ref<boolean>) => Promise<Result<boolean>> = (
  tool_id,
  loading,
) => {
  const url = `${getPrefix()}/${tool_id}`
  return del(url, undefined, {}, loading)
}

const putToolIcon: (id: string, data: any, loading?: Ref<boolean>) => Promise<Result<any>> = (
  id,
  data,
  loading,
) => {
  const url = `${getPrefix()}/${id}/edit_icon`
  return put(url, data, undefined, loading)
}

const exportTool = (id: string, name: string, loading?: Ref<boolean>) => {
  const url = `${getPrefix()}/${id}/export`
  return exportFile(name + '.tool', url, undefined, loading)
}

/**
 * 调试工具
 * @param 参数

 */
const postToolDebug: (data: any, loading?: Ref<boolean>) => Promise<Result<any>> = (
  data: any,
  loading,
) => {
  const url = `${getPrefix()}/debug`
  return post(url, data, undefined, loading)
}

const postImportTool: (data: any, loading?: Ref<boolean>) => Promise<Result<any>> = (
  data,
  loading,
) => {
  const url = `${getPrefix()}/import`
  return post(url, data, undefined, loading)
}

const postPylint: (code: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  code,
  loading,
) => {
  const url = `${getPrefix()}/pylint`
  return post(url, { code }, {}, loading)
}

/**
 * 调试Python代码
 * @param code Python代码
 * @param loading 加载状态
 */
const debugCode: (code: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  code,
  loading,
) => {
  const url = `${getPrefix()}/debug`
  return post(url, { code }, {}, loading)
}

/**
 * 检查Python代码语法
 * @param code Python代码
 * @param loading 加载状态
 */
const checkSyntax: (code: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  code,
  loading,
) => {
  const url = `${getPrefix()}/pylint`
  return post(url, { code }, {}, loading)
}

/**
 * 检查Python执行环境
 * @param loading 加载状态
 */
const checkEnvironment: (loading?: Ref<boolean>) => Promise<Result<any>> = (
  loading,
) => {
  const url = `${getPrefix()}/environment`
  return get(url, {}, loading)
}

/**
 * 工具商店-添加系统内置
 */
const addInternalTool: (
  tool_id: string,
  param: AddInternalToolParam,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (tool_id, param, loading) => {
  const url = `${getPrefix()}/${tool_id}/add_internal_tool`
  return post(url, param, undefined, loading)
}

export default {
  getToolList,
  getToolListPage,
  putTool,
  getToolById,
  postTool,
  postToolDebug,
  postImportTool,
  postPylint,
  exportTool,
  putToolIcon,
  delTool,
  addInternalTool,
  debugCode,
  checkSyntax,
  checkEnvironment,
}
