import { WorkflowType } from '@/enums/application'
import { t } from '@/locales'

// ============ Template node IDs (replaced on apply) ============
const FEISHU_RECV_ID = 'tpl-feishu-recv'
const MEMORY_ID = 'tpl-memory'
const SKILL_ID = 'tpl-skill'
const FEISHU_SEND_ID = 'tpl-feishu-send'
const REPLY_FEISHU_ID = 'tpl-reply-feishu'
const SEARCH_KB_ID = 'tpl-search-kb'
const AI_CHAT_ID = 'tpl-ai-chat'

// Fixed node IDs (never replaced)
const FIXED_IDS = new Set(['base-node', 'start-node'])

// ============ Helper: generate UUID ============
function generateId(): string {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID()
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}

// ============ Built-in base/start nodes ============
function makeBaseNode(x = 120, y = 260) {
  return {
    id: WorkflowType.Base,
    type: WorkflowType.Base,
    x,
    y,
    text: '',
    properties: {
      height: 728.375,
      stepName: t('views.applicationWorkflow.nodes.baseNode.label'),
      input_field_list: [],
      node_data: {
        name: '',
        desc: '',
        prologue: t('views.application.form.defaultPrologue'),
        tts_type: 'BROWSER',
      },
      config: {},
      showNode: true,
      user_input_config: { title: t('chat.userInput') },
      user_input_field_list: [],
    },
  }
}

function makeStartNode(x = 120, y = 930) {
  return {
    id: WorkflowType.Start,
    type: WorkflowType.Start,
    x,
    y,
    properties: {
      height: 364,
      stepName: t('views.applicationWorkflow.nodes.startNode.label'),
      config: {
        fields: [
          { label: t('views.applicationWorkflow.nodes.startNode.question'), value: 'question' },
        ],
        globalFields: [
          { label: t('views.applicationWorkflow.nodes.startNode.currentTime'), value: 'time' },
          { label: t('views.application.form.historyRecord.label'), value: 'history_context' },
          { label: t('chat.chatId'), value: 'chat_id' },
        ],
      },
      fields: [
        { label: t('views.applicationWorkflow.nodes.startNode.question'), value: 'question' },
      ],
      globalFields: [
        { label: t('views.applicationWorkflow.nodes.startNode.currentTime'), value: 'time' },
      ],
      showNode: true,
    },
  }
}

// ============ Helper: create edge ============
function edge(id: string, src: string, tgt: string) {
  return {
    id,
    sourceNodeId: src,
    targetNodeId: tgt,
    sourceAnchorId: `${src}_right`,
    targetAnchorId: `${tgt}_left`,
    type: 'app-edge',
  }
}

// ============ 飞书AI助手 Template ============
export const feishuAssistantTemplate = {
  name: '飞书AI助手',
  description: '开始 → 飞书接收指令 → 长期记忆 → 自动技能 → 飞书发送消息 → 指定回复',
  workflow: {
    nodes: [
      makeBaseNode(120, 260),
      makeStartNode(120, 930),
      {
        id: FEISHU_RECV_ID,
        type: WorkflowType.FeishuReceiveNode,
        x: 600,
        y: 930,
        properties: {
          height: 360,
          stepName: t('views.applicationWorkflow.nodes.feishuReceiveNode.label'),
          node_data: {
            mode: 'ws',
            chat_type_filter: 'all',
            require_at: false,
            history_count: 10,
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.feishuReceiveNode.fields.messageContent'), value: 'message_content' },
              { label: t('views.applicationWorkflow.nodes.feishuReceiveNode.fields.senderId'), value: 'sender_id' },
              { label: t('views.applicationWorkflow.nodes.feishuReceiveNode.fields.senderName'), value: 'sender_name' },
              { label: t('views.applicationWorkflow.nodes.feishuReceiveNode.fields.chatId'), value: 'chat_id' },
              { label: t('views.applicationWorkflow.nodes.feishuReceiveNode.fields.messageId'), value: 'message_id' },
              { label: t('views.applicationWorkflow.nodes.feishuReceiveNode.fields.chatType'), value: 'chat_type' },
            ],
          },
        },
      },
      {
        id: MEMORY_ID,
        type: WorkflowType.MemoryNode,
        x: 1080,
        y: 930,
        properties: {
          height: 340,
          stepName: t('views.applicationWorkflow.nodes.memoryNode.label'),
          node_data: {
            model_id: '',
            max_char_threshold: 5000,
            max_recall_depth: 5,
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.memoryNode.memoryContext'), value: 'memory_context' },
              { label: t('views.applicationWorkflow.nodes.memoryNode.currentContext'), value: 'current_context' },
              { label: t('views.applicationWorkflow.nodes.memoryNode.memoryPointCount'), value: 'memory_point_count' },
            ],
          },
        },
      },
      {
        id: SKILL_ID,
        type: WorkflowType.SkillNode,
        x: 1560,
        y: 930,
        properties: {
          height: 340,
          stepName: t('views.applicationWorkflow.nodes.skillNode.label'),
          node_data: {
            mode: 'single',
            model_id: '',
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.skillNode.answer'), value: 'answer' },
              { label: t('views.applicationWorkflow.nodes.skillNode.command'), value: 'command' },
              { label: t('views.applicationWorkflow.nodes.skillNode.rawOutput'), value: 'raw_output' },
            ],
          },
        },
      },
      {
        id: FEISHU_SEND_ID,
        type: WorkflowType.FeishuSendNode,
        x: 2040,
        y: 930,
        properties: {
          height: 340,
          stepName: t('views.applicationWorkflow.nodes.feishuSendNode.label'),
          node_data: {
            target_type: 'referencing',
            receive_id_ref: [FEISHU_RECV_ID, 'chat_id'],
            receive_id_type: 'chat_id',
            msg_type: 'text',
            content: `{{${t('views.applicationWorkflow.nodes.skillNode.label')}.answer}}`,
            is_result: false,
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.feishuSendNode.fields.messageId'), value: 'message_id' },
              { label: t('views.applicationWorkflow.nodes.feishuSendNode.fields.status'), value: 'status' },
            ],
          },
        },
      },
      {
        id: REPLY_FEISHU_ID,
        type: WorkflowType.Reply,
        x: 2520,
        y: 930,
        properties: {
          height: 210,
          stepName: t('views.applicationWorkflow.nodes.replyNode.label'),
          node_data: {
            reply_type: 'referencing',
            fields: [SKILL_ID, 'answer'],
            is_result: true,
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.replyNode.content'), value: 'answer' },
            ],
          },
        },
      },
    ],
    edges: [
      edge('tpl-e1', 'start-node', FEISHU_RECV_ID),
      edge('tpl-e2', FEISHU_RECV_ID, MEMORY_ID),
      edge('tpl-e3', MEMORY_ID, SKILL_ID),
      edge('tpl-e4', SKILL_ID, FEISHU_SEND_ID),
      edge('tpl-e5', FEISHU_SEND_ID, REPLY_FEISHU_ID),
    ],
  },
}

// ============ Rag问答 Template ============
export const ragQaTemplate = {
  name: 'Rag问答',
  description: '开始 → 知识库检索 → AI对话',
  workflow: {
    nodes: [
      makeBaseNode(120, 260),
      makeStartNode(120, 930),
      {
        id: SEARCH_KB_ID,
        type: WorkflowType.SearchKnowledge,
        x: 600,
        y: 930,
        properties: {
          height: 355,
          stepName: t('views.applicationWorkflow.nodes.searchKnowledgeNode.label'),
          node_data: {
            question_reference_address: ['start-node', 'question'],
            knowledge_id_list: [],
            show_knowledge: true,
            knowledge_setting: {
              search_mode: 'embedding',
              similarity: 0.6,
              top_n: 3,
              max_paragraph_char_number: 5000,
            },
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.searchKnowledgeNode.paragraph_list'), value: 'paragraph_list' },
              { label: t('views.applicationWorkflow.nodes.searchKnowledgeNode.is_hit_handling_method_list'), value: 'is_hit_handling_method_list' },
              { label: t('views.applicationWorkflow.nodes.searchKnowledgeNode.result'), value: 'data' },
              { label: t('views.applicationWorkflow.nodes.searchKnowledgeNode.directly_return'), value: 'directly_return' },
            ],
          },
        },
      },
      {
        id: AI_CHAT_ID,
        type: WorkflowType.AiChat,
        x: 1080,
        y: 930,
        properties: {
          height: 340,
          stepName: t('views.applicationWorkflow.nodes.aiChatNode.label'),
          node_data: {
            model_id: '',
            prompt: `已知信息：\n{{${t('views.applicationWorkflow.nodes.searchKnowledgeNode.label')}.data}}\n问题：\n{{${t('views.applicationWorkflow.nodes.startNode.label')}.question}}`,
            dialogue_type: 'WORKFLOW',
            dialogue_number: 5,
            is_result: true,
          },
          config: {
            fields: [
              { label: t('views.applicationWorkflow.nodes.aiChatNode.answer'), value: 'answer' },
              { label: t('views.applicationWorkflow.nodes.aiChatNode.think'), value: 'reasoning_content' },
            ],
          },
        },
      },
    ],
    edges: [
      edge('tpl-e1', 'start-node', SEARCH_KB_ID),
      edge('tpl-e2', SEARCH_KB_ID, AI_CHAT_ID),
    ],
  },
}

// ============ All built-in templates ============
export const builtinTemplates = [feishuAssistantTemplate, ragQaTemplate]

// ============ Apply template (replace IDs) ============
export function applyTemplate(template: { workflow: { nodes: any[]; edges: any[] } }) {
  const data = JSON.parse(JSON.stringify(template.workflow))
  const idMap: Record<string, string> = {}

  // 1. Generate new IDs for non-fixed nodes
  for (const node of data.nodes) {
    if (!FIXED_IDS.has(node.id)) {
      const newId = generateId()
      idMap[node.id] = newId
    }
  }

  // 2. Update node IDs
  for (const node of data.nodes) {
    if (idMap[node.id]) {
      node.id = idMap[node.id]
    }
  }

  // 3. Update edges
  for (const e of data.edges) {
    e.id = generateId()
    if (idMap[e.sourceNodeId]) {
      const oldSrc = e.sourceNodeId
      e.sourceNodeId = idMap[oldSrc]
      e.sourceAnchorId = e.sourceAnchorId.replace(oldSrc, idMap[oldSrc])
    }
    if (idMap[e.targetNodeId]) {
      const oldTgt = e.targetNodeId
      e.targetNodeId = idMap[oldTgt]
      e.targetAnchorId = e.targetAnchorId.replace(oldTgt, idMap[oldTgt])
    }
  }

  // 4. Update node_data references
  for (const node of data.nodes) {
    const nd = node.properties?.node_data
    if (!nd) continue

    // receive_id_ref: [nodeId, field]
    if (Array.isArray(nd.receive_id_ref) && nd.receive_id_ref.length >= 2) {
      const ref0 = nd.receive_id_ref[0]
      if (idMap[ref0]) nd.receive_id_ref[0] = idMap[ref0]
    }

    // question_reference_address: [nodeId, field]
    if (Array.isArray(nd.question_reference_address) && nd.question_reference_address.length >= 2) {
      const ref0 = nd.question_reference_address[0]
      if (idMap[ref0]) nd.question_reference_address[0] = idMap[ref0]
    }

    // fields: [nodeId, field] (reply node referencing)
    if (Array.isArray(nd.fields) && nd.fields.length >= 2) {
      const ref0 = nd.fields[0]
      if (idMap[ref0]) nd.fields[0] = idMap[ref0]
    }
  }

  return data
}
