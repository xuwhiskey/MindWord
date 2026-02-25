import { Result } from '@/request/Result'
import { get, post, del, put } from '@/request/index'
import { type Ref } from 'vue'

import useStore from '@/stores'

// 修复prefix构建，确保正确使用baseURL
const getPrefix = () => {
  const { user } = useStore()
  return `application/workspace/${user.getWorkspaceId()}`
}

/**
 * 获得文件夹列表
 * @params 参数
 *  source : APPLICATION, KNOWLEDGE, TOOL
 *  data : {name: string}
 */
const getFolder: (
  source: string,
  data?: any,
  loading?: Ref<boolean>,
) => Promise<Result<Array<any>>> = (source, data, loading) => {
  // 将大写的source转换为小写，匹配后端路由
  const sourceLower = source.toLowerCase()
  
  // 为不同资源类型使用对应的API路径
  const { user } = useStore()
  let url: string
  if (source === 'KNOWLEDGE') {
    url = `knowledge/workspace/${user.getWorkspaceId()}/knowledge/folder`
  } else if (source === 'TOOL') {
    // 工具文件夹使用 tool 模块的 API 路径
    url = `tool/workspace/${user.getWorkspaceId()}/tool/folder`
  } else {
    url = `${getPrefix()}/${sourceLower}/folder`
  }
  
  console.log('🔍 getFolder调用URL:', url)
  console.log('🔍 原始source:', source, '转换后:', sourceLower)
  return get(url, data, loading)
}

/**
 * 添加文件夹
 * @params 参数
 *  source : APPLICATION, KNOWLEDGE, TOOL
 {
 "name": "string",
 "desc": "string",
 "parent_id": "default"
 }
 */
const postFolder: (
  source: string,
  data?: any,
  loading?: Ref<boolean>,
) => Promise<Result<Array<any>>> = (source, data, loading) => {
  const { user } = useStore()
  const sourceLower = source.toLowerCase()
  let url: string
  if (source === 'TOOL') {
    url = `tool/workspace/${user.getWorkspaceId()}/tool/folder`
  } else {
    url = `${getPrefix()}/${sourceLower}/folder`
  }
  console.log('🔍 postFolder调用URL:', url)
  console.log('🔍 原始source:', source, '转换后:', sourceLower)
  return post(url, data, null, loading)
}

/**
 * 获得文件夹详情
 * @params 参数
 *  folder_id
 *  source : APPLICATION, KNOWLEDGE, TOOL
 */
const getFolderDetail: (
  folder_id: string,
  source: string,
  loading?: Ref<boolean>,
) => Promise<Result<Array<any>>> = (folder_id, source, loading) => {
  // 将大写的source转换为小写，匹配后端路由
  const sourceLower = source.toLowerCase()
  const url = `${getPrefix()}/${sourceLower}/folder/${folder_id}`
  console.log('🔍 getFolderDetail调用URL:', url)
  console.log('🔍 原始source:', source, '转换后:', sourceLower)
  return get(url, null, loading)
}
/**
 * 修改文件夹
 * @params 参数
 *  folder_id: string,
 *  source : APPLICATION, KNOWLEDGE, TOOL
 {
 "name": "string",
 "desc": "string",
 "parent_id": "default"
 }
 */
const putFolder: (
  folder_id: string,
  source: string,
  data?: any,
  loading?: Ref<boolean>,
) => Promise<Result<Array<any>>> = (folder_id, source, data, loading) => {
  // 将大写的source转换为小写，匹配后端路由
  const sourceLower = source.toLowerCase()
  const url = `${getPrefix()}/${sourceLower}/folder/${folder_id}`
  console.log('🔍 putFolder调用URL:', url)
  console.log('🔍 原始source:', source, '转换后:', sourceLower)
  return put(url, data, {}, loading)
}

/**
 * 删除文件夹
 * @params 参数
 *  folder_id
 *  source : APPLICATION, KNOWLEDGE, TOOL
 */
const delFolder: (
  folder_id: string,
  source: string,
  loading?: Ref<boolean>,
) => Promise<Result<boolean>> = (folder_id, source, loading) => {
  // 将大写的source转换为小写，匹配后端路由
  const sourceLower = source.toLowerCase()
  const url = `${getPrefix()}/${sourceLower}/folder/${folder_id}`
  console.log('🔍 delFolder调用URL:', url)
  console.log('🔍 原始source:', source, '转换后:', sourceLower)
  return del(url, undefined, {}, loading)
}

export default {
  getFolder,
  postFolder,
  getFolderDetail,
  putFolder,
  delFolder,
}
