import { Result } from '@/request/Result'
import { get, post, del, put, exportFile, exportExcel } from '@/request/index'
import { type Ref } from 'vue'
import type { pageRequest } from '@/api/type/common'
import type { knowledgeData } from '@/api/type/knowledge'

import useStore from '@/stores'

// 修复prefix构建，确保正确使用baseURL
const getPrefix = () => {
  const { user } = useStore()
  return `workspace/${user.getWorkspaceId()}/knowledge`
}

// 为了兼容性，保留prefix对象，但统一使用getPrefix()
const prefix: any = { _value: 'knowledge/workspace/' }
Object.defineProperty(prefix, 'value', {
  get: function () {
    return getPrefix()
  },
})

/**
 * 知识库列表（无分页）
 * @param 参数
 * param  {
    folder_id: "string",
    name: "string",
    tool_type: "string",
    desc: string,
  }
 */
const getKnowledgeList: (param?: any, loading?: Ref<boolean>) => Promise<Result<any>> = (
  param,
  loading,
) => {
  const url = getPrefix()
  return get(url, param, loading)
}

/**
 * 知识库分页列表
 * @param 参数
 * param  {
 "folder_id": "string",
 "name": "string",
 "tool_type": "string",
 desc: string,
 }
 */
const getKnowledgeListPage: (
  page: pageRequest,
  param?: any,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (page, param, loading) => {
  const url = `${getPrefix()}/${page.current_page}/${page.page_size}`
  return get(url, param, loading)
}

/**
 * 知识库详情
 * @param 参数 knowledge_id
 */
const getKnowledgeDetail: (knowledge_id: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  knowledge_id,
  loading,
) => {
  const url = `${getPrefix()}/${knowledge_id}`
  return get(url, undefined, loading)
}

/**
 * 修改知识库信息
 * @param 参数
 * knowledge_id
 * {
 "name": "string",
 "desc": true
 }
 */
const putKnowledge: (
  knowledge_id: string,
  data: any,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (knowledge_id, data, loading) => {
  return put(`${getPrefix()}/${knowledge_id}`, data, undefined, loading)
}

/**
 * 删除知识库
 * @param 参数 knowledge_id
 */
const delKnowledge: (knowledge_id: String, loading?: Ref<boolean>) => Promise<Result<boolean>> = (
  knowledge_id,
  loading,
) => {
  return del(`${getPrefix()}/${knowledge_id}`, undefined, {}, loading)
}

/**
 * 重建知识库数据库
 * @param 参数 force_rebuild 是否强制重建
 */
const rebuildDatabase: (force_rebuild?: boolean, loading?: Ref<boolean>) => Promise<Result<any>> = (
  force_rebuild = false,
  loading,
) => {
  const { user } = useStore()
  const url = `workspace/${user.getWorkspaceId()}/knowledge/rebuild-database?force_rebuild=${force_rebuild}`
  return post(url, {}, loading)
}

/**
 * 检查知识库数据库状态
 */
const checkDatabaseStatus: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  const { user } = useStore()
  const url = `workspace/${user.getWorkspaceId()}/knowledge/check-database-status`
  return get(url, loading)
}

/**
 * 修复知识库表结构缺失字段（如 document.is_active），不重建表、不丢数据
 */
const fixMissingColumns: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  const { user } = useStore()
  const url = `workspace/${user.getWorkspaceId()}/knowledge/fix-missing-columns`
  return post(url, {}, loading)
}

/**
 * 清除Milvus集合
 * @param 参数 collection_name 集合名称，如果不传则清除所有集合
 */
const clearMilvusCollections: (collection_name?: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  collection_name = '',
  loading,
) => {
  const { user } = useStore()
  const url = `workspace/${user.getWorkspaceId()}/knowledge/clear-milvus-collections`
  const params = collection_name ? { collection_name } : {}
  return post(url, params, loading)
}

/**
 * 获取Milvus集合列表
 */
const getMilvusCollections: (loading?: Ref<boolean>) => Promise<Result<any>> = (loading) => {
  const { user } = useStore()
  const url = `workspace/${user.getWorkspaceId()}/knowledge/milvus-collections`
  return get(url, loading)
}

/**
 * 向量化知识库
 * @param 参数 knowledge_id
 */
const putReEmbeddingKnowledge: (
  knowledge_id: string,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (knowledge_id, loading) => {
  return put(`${getPrefix()}/${knowledge_id}/embedding`, undefined, undefined, loading)
}

/**
 * 导出知识库
 * @param 参数 knowledge_id
 */
const exportKnowledge: (knowledge_id: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  knowledge_id,
  loading,
) => {
  return exportFile(`knowledge_${knowledge_id}.zip`, `${getPrefix()}/${knowledge_id}/export`, {}, loading)
}

/**
 * 导出知识库ZIP
 * @param 参数 knowledge_id
 */
const exportZipKnowledge: (knowledge_id: string, loading?: Ref<boolean>) => Promise<Result<any>> = (
  knowledge_id,
  loading,
) => {
  return exportFile(`knowledge_${knowledge_id}_zip.zip`, `${getPrefix()}/${knowledge_id}/export_zip`, {}, loading)
}

/**
 * 生成相关问题
 * @param 参数 knowledge_id
 */
const putGenerateRelated: (
  knowledge_id: string,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (knowledge_id, loading) => {
  return put(`${getPrefix()}/${knowledge_id}/generate_related`, undefined, undefined, loading)
}

/**
 * 知识库召回测试
 * @param 参数 knowledge_id
 */
const putKnowledgeHitTest: (
  knowledge_id: string,
  data: any,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (knowledge_id, data, loading) => {
  return put(`${getPrefix()}/${knowledge_id}/hit_test`, data, undefined, loading)
}

/**
 * 同步网页知识库
 * @param 参数 knowledge_id
 */
const putSyncWebKnowledge: (
  knowledge_id: string,
  sync_type: string,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (knowledge_id, sync_type, loading) => {
  return put(`${getPrefix()}/${knowledge_id}/sync`, undefined, { sync_type }, loading)
}

/**
 * 创建知识库
 * @param 参数
 * {
 "name": "string",
 "folder_id": "string",
 "desc": "string",
 "embedding": "string"
 }
 */
const postKnowledge: (data: knowledgeData, loading?: Ref<boolean>) => Promise<Result<any>> = (
  data,
  loading,
) => {
  return post(`${getPrefix()}/base`, data, undefined, loading, 1000 * 60 * 5)
}

/**
 * 获取当前用户可使用的向量化模型列表 (没用到)
 * @param application_id
 * @param loading
 * @query  { query_text: string, top_number: number, similarity: number }
 * @returns
 */
const getKnowledgeEmdeddingModel: (
  knowledge_id: string,
  loading?: Ref<boolean>,
) => Promise<Result<Array<any>>> = (knowledge_id, loading) => {
  return get(`${getPrefix()}/${knowledge_id}/emdedding_model`, loading)
}

/**
 * 获取当前用户可使用的模型列表
 * @param
 * @param loading
 * @returns
 */
const getKnowledgeModel: (loading?: Ref<boolean>) => Promise<Result<Array<any>>> = (loading) => {
  return get(`${getPrefix()}/model`, loading)
}

/**
 * 创建Web知识库
 * @param 参数
 * {
 "name": "string",
 "folder_id": "string",
 "desc": "string",
 "embedding": "string",
 "source_url": "string",
 "selector": "string"
 }
 */
const postWebKnowledge: (data: any, loading?: Ref<boolean>) => Promise<Result<any>> = (
  data,
  loading,
) => {
  return post(`${getPrefix()}/web`, data, undefined, loading)
}

// 创建飞书知识库
const postLarkKnowledge: (data: any, loading?: Ref<boolean>) => Promise<Result<Array<any>>> = (
  data,
  loading,
) => {
  return post(`${getPrefix()}/lark/save`, data, null, loading)
}

const putLarkKnowledge: (
  knowledge_id: string,
  data: any,
  loading?: Ref<boolean>
) => Promise<Result<any>> = (knowledge_id, data, loading) => {
  return put(`${getPrefix()}/lark/${knowledge_id}`, data, undefined, loading)
}

export default {
  getKnowledgeList,
  getKnowledgeListPage,
  getKnowledgeDetail,
  putKnowledge,
  delKnowledge,
  putReEmbeddingKnowledge,
  exportKnowledge,
  exportZipKnowledge,
  putGenerateRelated,
  putKnowledgeHitTest,
  putSyncWebKnowledge,
  postKnowledge,
  getKnowledgeModel,
  postWebKnowledge,
  postLarkKnowledge,
  putLarkKnowledge,
  rebuildDatabase,
  checkDatabaseStatus,
  fixMissingColumns,
  clearMilvusCollections,
  getMilvusCollections
}
