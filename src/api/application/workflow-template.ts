import { get, post, del } from '@/request/index'
import type { Ref } from 'vue'
import type { Result } from '@/request/Result'

const prefix = '/workflow-template'

/**
 * 获取工作流模板列表（用户自建）
 */
const listTemplates: (loading?: Ref<boolean>) => Promise<Result<any[]>> = (loading) => {
  return get(`${prefix}/list`, undefined, loading)
}

/**
 * 保存当前工作流为模板
 */
const saveTemplate: (
  data: { name: string; description?: string; workflow_data: any },
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (data, loading) => {
  return post(`${prefix}/save`, data, undefined, loading)
}

/**
 * 删除用户模板
 */
const deleteTemplate: (
  template_id: string,
  loading?: Ref<boolean>,
) => Promise<Result<any>> = (template_id, loading) => {
  return del(`${prefix}/${template_id}`, undefined, {}, loading)
}

export default {
  listTemplates,
  saveTemplate,
  deleteTemplate,
}
