export default {
  title: '应用',
  appInfoHeader: '应用信息',
  settingTab: {
    appInfo: '应用信息',
    prompt: '提示词设置',
    knowledge: '关联知识库',
  },
  createApplication: '创建简易应用',
  createWorkFlowApplication: '创建高级编排应用',
  importApplication: '导入应用',
  copyApplication: '复制应用',
  workflow: '高级编排',
  simple: '简单应用',
  simplePlaceholder: '适用于初级用户使用表单设置构建AI对话助手',
  workflowPlaceholder: '适用于高级用户使用低代码拖拉拽方式构建复杂逻辑的AI对话助手',
  
  // 新增的创建功能相关翻译
  create: {
    title: '创建应用',
  },
  import: '导入应用',
  importPlaceholder: '从文件导入已创建的应用',
  
  // 新增的列表相关翻译
  list: {
    title: '应用列表',
  },
  
  // 新增的统计信息相关翻译
  stats: {
    title: '统计信息',
    total: '总数',
    published: '已发布',
    draft: '草稿',
  },
  
  // 新增的类型相关翻译
  type: '应用类型',
  
  appTest: '调试预览',
  searchBar: {
    placeholder: '按名称搜索',
  },
  status: {
    published: '已发布',
    unpublished: '未发布',
  },

  operation: {
    addModel: '添加模型',
    toChat: '去对话',
    iconSetting: '图标设置',
    toChatUnpublishedTip: '请先发布应用后再进行对话',
    getTokenFailed: '获取访问令牌失败，请稍后重试',
    publish: '发布',
  },
  iconSetting: {
    preview: '图标预览',
    upload: '选择图片',
    tip: '支持 JPG、PNG、SVG、WebP 格式，单张不超过 2MB，建议尺寸 256×256 像素。',
    typeError: '仅支持 JPG、PNG、SVG、WebP 格式的图片',
    sizeError: '图片大小不能超过 2MB',
  },
  delete: {
    confirmTitle: '是否删除应用：',
    confirmMessage: '删除后该应用将不再提供服务，请谨慎操作。',
  },
  tip: {
    publishSuccess: '发布成功',
    ExportError: '导出失败',
    professionalMessage: '社区版最多支持 5 个应用，如需拥有更多应用，请升级为专业版。',
    saveErrorMessage: '保存失败，请检查输入或稍后再试',
    loadingErrorMessage: '加载配置失败，请检查输入或稍后再试',
  },
  form: {
    appName: {
      label: '名称',
      placeholder: '请输入应用名称',
      requiredMessage: '请输入应用名称',
    },
    appDescription: {
      label: '描述',
      placeholder: '描述该应用的应用场景及用途，如：XXX 小助手回答用户提出的 XXX 产品使用问题',
    },
    appType: {
      label: '类型',
      simplePlaceholder: '适合新手创建小助手',
      workflowPlaceholder: '适合高级用户自定义小助手的工作流',
    },
    appTemplate: {
      blankApp: {
        title: '空白创建',
      },
      assistantApp: {
        title: '知识库问答助手',
        description: '基于用户问题，检索知识库相关内容作为AI模型的参考内容',
      },
    },
    aiModel: {
      label: 'AI 模型',
      placeholder: '请选择 AI 模型',
    },
    roleSettings: {
      label: '系统角色',
      placeholder: '你是 xxx 小助手',
    },
    prompt: {
      label: '提示词',
      noReferences: ' (无引用知识库)',
      references: ' (引用知识库)',
      placeholder: '请输入提示词',
      requiredMessage: '请输入提示词',
      tooltip:
        '通过调整提示词内容，可以引导大模型聊天方向，该提示词会被固定在上下文的开头，可以使用变量。',
      noReferencesTooltip:
        '通过调整提示词内容，可以引导大模型聊天方向，该提示词会被固定在上下文的开头。可以使用变量：{question} 是用户提出问题的占位符。',
      referencesTooltip:
        '通过调整提示词内容，可以引导大模型聊天方向，该提示词会被固定在上下文的开头。可以使用变量：{data} 是引用知识库中分段的占位符；{question} 是用户提出问题的占位符。',
      defaultPrompt: `已知信息：{data}
用户问题：{question}
回答要求：
- 请使用中文回答用户问题`,
    },
    historyRecord: {
      label: '历史聊天记录',
    },
    relatedKnowledge: {
      label: '关联知识库',
      placeholder: '关联的知识库展示在这里',
    },
    multipleRoundsDialogue: '多轮对话',

    prologue: '开场白',
    defaultPrologue:
      '您好，我是 XXX 小助手，您可以向我提出 XXX 使用问题。\n- XXX 主要功能有什么？\n- XXX 如何收费？\n- 需要转人工服务',

    problemOptimization: {
      label: '问题优化',
      tooltip: '根据历史聊天优化完善当前问题，更利于匹配知识点。',
    },
    reasoningContent: {
      label: '输出思考',
      tooltip: '请根据模型返回的思考标签设置，标签中间的内容将会认定为思考过程',
      start: '开始',
      end: '结束',
    },
  },

  dialog: {
    addKnowledge: '添加关联知识库',
    addKnowledgePlaceholder: '所选知识库必须使用相同的 Embedding 模型',
    selectSearchMode: '检索模式',
    vectorSearch: '向量检索',
    vectorSearchTooltip: '向量检索是一种基于向量相似度的检索方式，适用于知识库中的大数据量场景。',
    fullTextSearch: '全文检索',
    fullTextSearchTooltip: '全文检索是一种基于文本相似度的检索方式，适用于知识库中的小数据量场景。',
    hybridSearch: '混合检索',
    hybridSearchTooltip:
      '混合检索是一种基于向量和文本相似度的检索方式，适用于知识库中的中等数据量场景。',
    similarityThreshold: '相似度高于',
    similarityTooltip: '相似度越高相关性越强。',
    topReferences: '引用分段数 TOP',
    maxCharacters: '最多引用字符数',
    noReferencesAction: '无引用知识库分段时',
    continueQuestioning: '继续向 AI 模型提问',
    provideAnswer: '指定回答内容',
    designated_answer:
      '你好，我是 XXX 小助手，我的知识库只包含了 XXX 产品相关知识，请重新描述您的问题。',
    defaultPrompt1:
      '()里面是用户问题,根据上下文回答揣测用户问题({question}) 要求: 输出一个补全问题，并且放在',
    defaultPrompt2: '标签中',
  },
  hitTest: {
    title: '召回测试',
    text: '针对用户提问调试段落匹配情况，保障回答效果。',
    emptyMessage1: '召回测试结果将显示在这里',
    emptyMessage2: '没有找到匹配的分段',
    resultLabel: '找到 {count} 条匹配结果',
  },
  publishTime: '发布时间',
}
