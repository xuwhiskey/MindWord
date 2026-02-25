import * as knowledgeWorkspaceApi from '@/api/knowledge/knowledge'
import * as documentWorkspaceApi from '@/api/knowledge/document'
import * as paragraphWorkspaceApi from '@/api/knowledge/paragraph'
import * as modelWorkspaceApi from '@/api/model/model'
import * as toolWorkspaceApi from '@/api/tool/tool'
import * as applicationWorkspaceApi from '@/api/application/application'
import * as chatUserWorkspaceApi from '@/api/chat-user/chat-user'
import * as sharedWorkspaceApi from '@/api/shared-workspace'
import * as toolSystemShareApi from '@/api/system-shared/tool'
import * as modelSystemShareApi from '@/api/system-shared/model'
import * as knowledgeSystemShareApi from '@/api/system-shared/knowledge'
import * as documentSystemShareApi from '@/api/system-shared/document'
import * as paragraphSystemShareApi from '@/api/system-shared/paragraph'
import * as chatUserSystemShareApi from '@/api/system-shared/chat-user'
import * as workspaceApi from '@/api/workspace/workspace'
import * as systemUserApi from '@/api/user/user'

// 普通 API
const workspaceApiMap = {
  knowledge: knowledgeWorkspaceApi,
  model: modelWorkspaceApi,
  tool: toolWorkspaceApi,
  application: applicationWorkspaceApi,
  document: documentWorkspaceApi,
  paragraph: paragraphWorkspaceApi,
  chatUser: chatUserWorkspaceApi,
  workspace: workspaceApi,
} as any

// 系统分享 API
const systemShareApiMap = {
  knowledge: knowledgeSystemShareApi,
  model: modelSystemShareApi,
  tool: toolSystemShareApi,
  application: sharedWorkspaceApi,
  document: documentSystemShareApi,
  paragraph: paragraphSystemShareApi,
  chatUser: chatUserSystemShareApi,
  workspace: systemUserApi, // 共享的应该查全部人吧
} as any

// 资源管理 API (已删除)
const systemManageApiMap = {} as any

const data = {
  systemShare: systemShareApiMap,
  workspace: workspaceApiMap,
  systemManage: systemManageApiMap,
  workspaceShare: workspaceApiMap,
}
/** 动态导入 API 模块的函数
 *  loadSharedApi('knowledge', true,'systemShare')
 */
export function loadSharedApi({
  type,
  isShared,
  systemType,
}: {
  type: string
  isShared?: boolean | undefined
  systemType?: 'systemShare' | 'workspace' | 'systemManage' | 'workspaceShare'
}) {
  const mod: any = isShared
    ? sharedWorkspaceApi
    : data[systemType || 'workspace'][type]
  return (mod && (mod as any).default) ? (mod as any).default : mod
}
