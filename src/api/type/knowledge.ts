interface knowledgeData {
  name: string
  folder_id?: string
  desc: string
  embedding_model_id?: string
  workspace_id?: string
  type?: number
  scope?: string
  model_id?: string
  hit_handling_method?: string
  documents?: Array<any>
  // 网页知识库特有字段
  source_url?: string
  selector?: string
}

export type { knowledgeData }
