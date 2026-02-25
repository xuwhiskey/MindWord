import KnowledgeApi from '@/api/knowledge/knowledge'
import { arraySort } from '@/utils/array'

export interface KnowledgeSearchParams {
  query_text: string
  similarity?: number
  top_number?: number
  search_mode?: 'embedding' | 'keywords' | 'blend'
  max_response_time?: number
  content_filter?: 'smart' | 'none'
  vector_weight?: number
  jaccard_weight?: number
  frequency_weight?: number
  continuous_weight?: number
}

export interface KnowledgeSearchResult {
  id: string
  title: string
  content: string
  similarity: number
  search_mode: string
  document_name?: string
  comprehensive_score?: number
  jaccard_similarity?: number
  word_frequency_similarity?: number
  continuous_similarity?: number
}

export interface KnowledgeSearchResponse {
  results: KnowledgeSearchResult[]
  total?: number
}

/**
 * 知识库检索服务
 * 复用召回测试的功能，用于在应用中检索知识库内容
 */
export class KnowledgeSearchService {
  private knowledgeIds: string[] = []
  private defaultParams: Partial<KnowledgeSearchParams> = {
    similarity: 0.6,
    top_number: 5,
    search_mode: 'embedding',
    max_response_time: 30,
    content_filter: 'smart',
    vector_weight: 0.4,
    jaccard_weight: 0.2,
    frequency_weight: 0.2,
    continuous_weight: 0.2,
  }

  constructor(knowledgeIds: string[] = []) {
    this.knowledgeIds = knowledgeIds
  }

  /**
   * 设置关联的知识库ID列表
   */
  setKnowledgeIds(knowledgeIds: string[]) {
    this.knowledgeIds = knowledgeIds
  }

  /**
   * 设置默认检索参数
   */
  setDefaultParams(params: Partial<KnowledgeSearchParams>) {
    this.defaultParams = { ...this.defaultParams, ...params }
  }

  /**
   * 在多个知识库中检索相关内容
   */
  async searchMultipleKnowledge(
    queryText: string,
    customParams?: Partial<KnowledgeSearchParams>,
    loading?: any
  ): Promise<KnowledgeSearchResult[]> {
    if (!this.knowledgeIds.length) {
      console.warn('🔍 没有关联的知识库，跳过检索')
      return []
    }

    if (!queryText?.trim()) {
      console.warn('🔍 查询文本为空，跳过检索')
      return []
    }

    const searchParams: KnowledgeSearchParams = {
      query_text: queryText.trim(),
      ...this.defaultParams,
      ...customParams,
    }

    console.log('�� 开始知识库检索:', {
      knowledgeIds: this.knowledgeIds,
      searchParams
    })

    const allResults: KnowledgeSearchResult[] = []

    try {
      // 并行检索所有关联的知识库
      const searchPromises = this.knowledgeIds.map(async (knowledgeId) => {
        try {
          const response = await KnowledgeApi.putKnowledgeHitTest(
            knowledgeId,
            searchParams,
            loading
          )
          
          if (response?.data?.results && Array.isArray(response.data.results)) {
            return response.data.results
          } else if (response?.data && Array.isArray(response.data)) {
            // 兼容旧的数据格式
            return response.data
          } else {
            console.warn(`�� 知识库 ${knowledgeId} 返回数据格式异常:`, response?.data)
            return []
          }
        } catch (error) {
          console.error(`❌ 知识库 ${knowledgeId} 检索失败:`, error)
          return []
        }
      })

      const results = await Promise.all(searchPromises)
      
      // 合并所有结果
      results.forEach((knowledgeResults, index) => {
        const knowledgeId = this.knowledgeIds[index]
        knowledgeResults.forEach((result: any) => {
          // 添加知识库ID标识
          result.knowledge_id = knowledgeId
          allResults.push(result)
        })
      })

      // 按综合评分排序
      const sortedResults = arraySort(allResults, 'comprehensive_score', true)
      
      // 限制返回数量
      const finalResults = sortedResults.slice(0, searchParams.top_number || 5)
      
      console.log('✅ 知识库检索完成:', {
        totalResults: allResults.length,
        finalResults: finalResults.length,
        results: finalResults
      })

      return finalResults
    } catch (error) {
      console.error('❌ 知识库检索失败:', error)
      return []
    }
  }

  /**
   * 在单个知识库中检索内容
   */
  async searchSingleKnowledge(
    knowledgeId: string,
    queryText: string,
    customParams?: Partial<KnowledgeSearchParams>,
    loading?: any
  ): Promise<KnowledgeSearchResult[]> {
    if (!queryText?.trim()) {
      console.warn('🔍 查询文本为空，跳过检索')
      return []
    }

    const searchParams: KnowledgeSearchParams = {
      query_text: queryText.trim(),
      ...this.defaultParams,
      ...customParams,
    }

    console.log('🔍 开始单个知识库检索:', {
      knowledgeId,
      searchParams
    })

    try {
      const response = await KnowledgeApi.putKnowledgeHitTest(
        knowledgeId,
        searchParams,
        loading
      )
      
      if (response?.data?.results && Array.isArray(response.data.results)) {
        const results = response.data.results
        // 按综合评分排序
        const sortedResults = arraySort(results, 'comprehensive_score', true)
        
        console.log('✅ 单个知识库检索完成:', {
          knowledgeId,
          totalResults: results.length,
          finalResults: sortedResults.length
        })
        
        return sortedResults
      } else if (response?.data && Array.isArray(response.data)) {
        // 兼容旧的数据格式
        const results = response.data
        const sortedResults = arraySort(results, 'comprehensive_score', true)
        return sortedResults
      } else {
        console.warn('🔍 知识库返回数据格式异常:', response?.data)
        return []
      }
    } catch (error) {
      console.error('❌ 单个知识库检索失败:', error)
      return []
    }
  }

  /**
   * 格式化检索结果为引用文本
   */
  formatResultsAsReferences(results: KnowledgeSearchResult[]): string {
    if (!results.length) {
      return ''
    }

    const references = results.map((result, index) => {
      const source = result.document_name || '未知文档'
      const title = result.title || '无标题'
      const content = result.content || ''
      const similarity = (result.similarity * 100).toFixed(1)
      
      return `[${index + 1}] ${title}\n来源: ${source}\n相似度: ${similarity}%\n内容: ${content}`
    }).join('\n\n')

    return `参考文档:\n${references}`
  }

  /**
   * 获取检索结果的摘要信息
   */
  getResultsSummary(results: KnowledgeSearchResult[]): {
    total: number
    averageSimilarity: number
    sources: string[]
  } {
    if (!results.length) {
      return { total: 0, averageSimilarity: 0, sources: [] }
    }

    const total = results.length
    const averageSimilarity = results.reduce((sum, result) => sum + result.similarity, 0) / total
    const sources = [...new Set(results.map(result => result.document_name).filter((name): name is string => Boolean(name)))]

    return {
      total,
      averageSimilarity,
      sources
    }
  }
}

/**
 * 创建知识库检索服务实例
 */
export function createKnowledgeSearchService(knowledgeIds: string[] = []): KnowledgeSearchService {
  return new KnowledgeSearchService(knowledgeIds)
}

export default KnowledgeSearchService