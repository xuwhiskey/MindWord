export default {
  title: '應用',
  appInfoHeader: '應用資訊',
  settingTab: {
    appInfo: '應用資訊',
    prompt: '提示詞設定',
    knowledge: '關聯知識庫',
  },
  createApplication: '建立簡易應用',
  createWorkFlowApplication: '建立進階編排應用',
  importApplication: '匯入應用',
  copyApplication: '複製應用',
  workflow: '進階編排',
  simple: '簡單配置',
  simplePlaceholder: '適用於初級用戶使用表單設定構建AI對話助手',
  workflowPlaceholder: '適用於高階用戶使用低代碼拖拉拽方式構建複雜邏輯的AI對話助手',
  appTest: '調試預覽',
  searchBar: {
    placeholder: '按名稱搜尋',
  },
  status: {
    published: '已發布',
    unpublished: '未發布',
  },
  operation: {
    toChat: '去對話',
    iconSetting: '圖標設置',
    toChatUnpublishedTip: '請先發布應用後再進行對話',
    getTokenFailed: '取得存取令牌失敗，請稍後重試',
    publish: '發布',
    addModel: '新增模型',
  },
  iconSetting: {
    preview: '圖標預覽',
    upload: '選擇圖片',
    tip: '支援 JPG、PNG、SVG、WebP 格式，單張不超過 2MB，建議尺寸 256×256 像素。',
    typeError: '僅支援 JPG、PNG、SVG、WebP 格式的圖片',
    sizeError: '圖片大小不能超過 2MB',
  },
  delete: {
    confirmTitle: '是否刪除應用：',
    confirmMessage: '刪除後該應用將不再提供服務，請謹慎操作。',
  },
  tip: {
    publishSuccess: '發布成功',
    ExportError: '匯出失敗',
    professionalMessage: '社群版最多支援 5 個應用，如需擁有更多應用，請升級為專業版。',
    saveErrorMessage: '儲存失敗，請檢查輸入或稍後再試',
    loadingErrorMessage: '載入配置失敗，請檢查輸入或稍後再試',
  },
  form: {
    appName: {
      label: '名稱',
      placeholder: '請輸入應用名稱',
      requiredMessage: '請輸入應用名稱',
    },
    appDescription: {
      label: '描述',
      placeholder: '描述該應用的應用場景及用途，如：XXX 小助手回答用戶提出的 XXX 產品使用問題',
    },
    appType: {
      label: '類型',
      simplePlaceholder: '適合新手建立小助手',
      workflowPlaceholder: '適合高階用戶自訂小助手的工作流程',
    },

    appTemplate: {
      blankApp: {
        title: '空白创建',
      },
      assistantApp: {
        title: '知識庫問答助手',
        description: '基於用戶問題，檢索知識庫相關內容作爲AI模型的參考內容',
      },
    },
    aiModel: {
      label: 'AI 模型',
      placeholder: '請選擇 AI 模型',
    },
    roleSettings: {
      label: '角色設定',
      placeholder: '你是 xxx 小助手',
    },
    prompt: {
      label: '提示詞',
      noReferences: ' (無引用知識庫)',
      references: ' (引用知識庫)',
      placeholder: '請輸入提示詞',
      requiredMessage: '請輸入提示詞',
      tooltip: '透過調整提示詞內容，可以引導大模型對話方向，該提示詞會被固定在上下文的開頭。',

      noReferencesTooltip:
        '透過調整提示詞內容，可以引導大模型對話方向，該提示詞會被固定在上下文的開頭。可以使用變數：{question} 是用戶提出問題的佔位符。',
      referencesTooltip:
        '透過調整提示詞內容，可以引導大模型對話方向，該提示詞會被固定在上下文的開頭。可以使用變數：{data} 是引用知識庫中分段的佔位符；{question} 是用戶提出問題的佔位符。',
      defaultPrompt: `已知資訊：{data}
用戶問題：{question}
回答要求：
- 請使用中文回答用戶問題`,
    },
    historyRecord: {
      label: '歷史對話紀錄',
    },
    relatedKnowledge: {
      label: '關聯知識庫',
      placeholder: '關聯的知識庫展示在這裡',
    },
    multipleRoundsDialogue: '多輪對話',

    prologue: '開場白',
    defaultPrologue:
      '您好，我是 XXX 小助手，您可以向我提出 XXX 使用問題。\n- XXX 主要功能有什麼？\n- XXX 如何收費？\n- 需要轉人工服務',

    problemOptimization: {
      label: '問題優化',
      tooltip: '根據歷史對話優化完善當前問題，更利於匹配知識點。',
    },
    reasoningContent: {
      label: '輸出思考',
      tooltip: '請根據模型返回的思考標簽設置，標簽中間的內容將會認定爲思考過程',
      start: '開始',
      end: '結束',
    },
  },

  dialog: {
    addKnowledge: '新增關聯知識庫',
    addKnowledgePlaceholder: '所選知識庫必須使用相同的 Embedding 模型',

    selectSearchMode: '檢索模式',
    vectorSearch: '向量檢索',
    vectorSearchTooltip: '向量檢索是一種基於向量相似度的檢索方式，適用於知識庫中的大數據量場景。',
    fullTextSearch: '全文檢索',
    fullTextSearchTooltip: '全文檢索是一種基於文本相似度的檢索方式，適用於知識庫中的小數據量場景。',
    hybridSearch: '混合檢索',
    hybridSearchTooltip:
      '混合檢索是一種基於向量和文本相似度的檢索方式，適用於知識庫中的中等數據量場景。',
    similarityThreshold: '相似度高於',
    similarityTooltip: '相似度越高相關性越強。',
    topReferences: '引用分段數 TOP',
    maxCharacters: '最多引用字元數',
    noReferencesAction: '無引用知識庫分段時',
    continueQuestioning: '繼續向 AI 模型提問',
    provideAnswer: '指定回答內容',
    designated_answer:
      '你好，我是 XXX 小助手，我的知識庫只包含了 XXX 產品相關知識，請重新描述您的問題。',
    defaultPrompt1:
      '()裡面是用戶問題,根據上下文回答揣測用戶問題({question}) 要求: 輸出一個補全問題,並且放在',
    defaultPrompt2: '標籤中',
  },
  hitTest: {
    title: '召回測試',
    text: '針對用戶提問調試段落匹配情況，保障回答效果。',
    emptyMessage1: '召回測試結果將顯示在這裡',
    emptyMessage2: '沒有找到匹配的分段',
    resultLabel: '找到 {count} 條匹配結果',
  },
  publishTime: '發佈時間',
}
