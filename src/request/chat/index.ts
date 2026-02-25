import axios, { type InternalAxiosRequestConfig, AxiosHeaders } from 'axios'
import { MsgError } from '@/utils/message'
import type { NProgress } from 'nprogress'
import type { Ref } from 'vue'
import type { Result } from '@/request/Result'
import useStore from '@/stores'

import { ref, type WritableComputedRef } from 'vue'

const axiosConfig = {
  baseURL: '/chat/api',
  withCredentials: false,
  timeout: 600000,
  headers: {},
}

const instance = axios.create(axiosConfig)

/* 设置请求拦截器 */
instance.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (config.headers === undefined) {
      config.headers = new AxiosHeaders()
    }
    const { user, login, chatUser } = useStore()
    // 聊天端使用 chatUser 的 token（匿名/密码登录后设置），管理端使用 login 的 token
    const token = chatUser?.getToken?.() || login.getToken()
    const language = user.getLanguage()
    config.headers['Accept-Language'] = `${language}`
    if (token) {
      config.headers['AUTHORIZATION'] = `Bearer ${token}`
    }
    // 聊天端携带应用 access_token，供 GET /chat/profile 返回应用信息
    const accessToken = chatUser?.accessToken
    if (accessToken) {
      config.headers['X-Access-Token'] = accessToken
    }
    return config
  },
  (err: any) => {
    return Promise.reject(err)
  },
)

//设置响应拦截器
instance.interceptors.response.use(
  (response: any) => {
    if (response.data) {
      if (response.data.code !== 200 && !(response.data instanceof Blob)) {
        MsgError(response.data.message)
        return Promise.reject(response.data)
      }
    }
    return response
  },
  (err: any) => {
    if (err.code === 'ECONNABORTED') {
      MsgError(err.message)
      console.error(err)
    }
    return Promise.reject(err)
  },
)

export const request = instance

/* 简化请求方法，统一处理返回结果，并增加loading处理，这里以{success,data,message}格式的返回值为例，具体项目根据实际需求修改 */
const promise: (
  request: Promise<any>,
  loading?: NProgress | Ref<boolean> | WritableComputedRef<boolean>,
) => Promise<Result<any>> = (request, loading = ref(false)) => {
  return new Promise((resolve, reject) => {
    if ((loading as NProgress).start) {
      ;(loading as NProgress).start()
    } else {
      ;(loading as Ref).value = true
    }
    request
      .then((res: any) => {
        if ((loading as NProgress).done) {
          ;(loading as NProgress).done()
        } else {
          ;(loading as Ref).value = false
        }
        if (res.data instanceof Blob) {
          resolve(res.data)
        } else {
          resolve(res.data)
        }
      })
      .catch((err: any) => {
        if ((loading as NProgress).done) {
          ;(loading as NProgress).done()
        } else {
          ;(loading as Ref).value = false
        }
        reject(err)
      })
  })
}

export const get: (
  url: string,
  params?: unknown,
  loading?: NProgress | Ref<boolean>,
  timeout?: number,
) => Promise<Result<any>> = (
  url: string,
  params: unknown,
  loading?: NProgress | Ref<boolean>,
  timeout?: number,
) => {
  return promise(
    instance.get(url, {
      params,
      timeout: timeout || 600000,
    }),
    loading,
  )
}

export const post: (
  url: string,
  data?: unknown,
  params?: unknown,
  loading?: NProgress | Ref<boolean>,
  timeout?: number,
) => Promise<Result<any> | any> = (url, data, params, loading, timeout) => {
  return promise(
    instance.post(url, data, {
      params,
      timeout: timeout || 600000,
    }),
    loading,
  )
}

export const put: (
  url: string,
  data?: unknown,
  params?: unknown,
  loading?: NProgress | Ref<boolean>,
  timeout?: number,
) => Promise<Result<any>> = (url, data, params, loading, timeout) => {
  return promise(
    instance.put(url, data, {
      params,
      timeout: timeout || 600000,
    }),
    loading,
  )
}

export const del: (
  url: string,
  params?: unknown,
  data?: unknown,
  loading?: NProgress | Ref<boolean>,
  timeout?: number,
) => Promise<Result<any>> = (url, params, data, loading, timeout) => {
  return promise(
    instance.delete(url, {
      params,
      data,
      timeout: timeout || 600000,
    }),
    loading,
  )
}

export const postStream = async (url: string, data?: any) => {
  // 1. 获取 Base URL
  // 与后端和 Vite 代理保持一致：统一走 /chat/api
  // （简单应用与高级编排都共用这一前缀）
  const baseUrl = '/chat/api'
  
  // 拼接完整 URL (移除多余的斜杠)
  const cleanBase = baseUrl.endsWith('/') ? baseUrl.slice(0, -1) : baseUrl
  const cleanUrl = url.startsWith('/') ? url : `/${url}`
  const fullUrl = `${cleanBase}${cleanUrl}`

  // 2. 获取鉴权信息（与聊天 axios 拦截器保持一致）
  const { user, login, chatUser } = useStore()
  // 聊天端优先使用 chatUser 的 token（匿名/密码登录后设置），否则回退到管理端登录 token
  const token = (chatUser && typeof chatUser.getToken === 'function' && chatUser.getToken()) || login.getToken()
  const language = user.getLanguage()
  // 聊天端携带应用 access_token，供 GET /chat/profile 及后端识别应用
  const accessToken = (chatUser as any)?.accessToken

  // 3. 发起 Fetch 请求
  const response = await fetch(fullUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept-Language': `${language}`,
      // 添加认证头（与 axios 拦截器保持同名）
      AUTHORIZATION: token ? `Bearer ${token}` : '',
      ...(accessToken ? { 'X-Access-Token': accessToken } : {}),
    },
    body: JSON.stringify(data),
  })

  // 4. 错误处理
  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(errorText || `Request failed with status ${response.status}`)
  }

  // 5. 直接返回 response 对象，让调用方通过 response.body.getReader() 读取流
  return response
}

export const exportExcel: (
  fileName: string,
  url: string,
  params: any,
  loading?: NProgress | Ref<boolean>,
) => Promise<any> = (
  fileName: string,
  url: string,
  params: any,
  loading?: NProgress | Ref<boolean>,
) => {
  return promise(
    instance.get(url, {
      params,
      responseType: 'blob',
    }),
    loading,
  ).then((res: any) => {
    const blob = new Blob([res], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    link.download = fileName
    link.click()
    window.URL.revokeObjectURL(link.href)
  })
}

function extractFilename(contentDisposition: string) {
  const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/
  const matches = filenameRegex.exec(contentDisposition)
  if (matches != null && matches[1]) {
    let filename = matches[1].replace(/['"]/g, '')
    // 处理中文文件名
    try {
      filename = decodeURIComponent(filename)
    } catch (e) {
      // 如果解码失败，使用原始文件名
    }
    return filename
  }
  return null
}

export const exportFile: (
  fileName: string,
  url: string,
  params: any,
  loading?: NProgress | Ref<boolean>,
) => Promise<any> = (
  fileName: string,
  url: string,
  params: any,
  loading?: NProgress | Ref<boolean>,
) => {
  return promise(
    instance.get(url, {
      params,
      responseType: 'blob',
    }),
    loading,
  ).then((res: any) => {
    const blob = new Blob([res], {
      type: 'application/octet-stream',
    })
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    
    // 尝试从响应头中获取文件名
    const contentDisposition = res.headers?.['content-disposition']
    let finalFileName = fileName
    if (contentDisposition) {
      const extractedFilename = extractFilename(contentDisposition)
      if (extractedFilename) {
        finalFileName = extractedFilename
      }
    }
    
    link.download = finalFileName
    link.click()
    window.URL.revokeObjectURL(link.href)
  })
}

export const exportExcelPost: (
  fileName: string,
  url: string,
  params: any,
  data: any,
  loading?: NProgress | Ref<boolean>,
) => Promise<any> = (
  fileName: string,
  url: string,
  params: any,
  data: any,
  loading?: NProgress | Ref<boolean>,
) => {
  return promise(
    instance.post(url, data, {
      params,
      responseType: 'blob',
    }),
    loading,
  ).then((res: any) => {
    const blob = new Blob([res], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    link.download = fileName
    link.click()
    window.URL.revokeObjectURL(link.href)
  })
}

export const download: (
  url: string,
  method: string,
  data?: any,
  params?: any,
  loading?: NProgress | Ref<boolean>,
) => Promise<any> = (
  url: string,
  method: string,
  data?: any,
  params?: any,
  loading?: NProgress | Ref<boolean>,
) => {
  return promise(
    instance.request({
      url,
      method,
      data,
      params,
      responseType: 'blob',
    }),
    loading,
  )
}

export const socket = (url: string) => {
  return new WebSocket(url)
}
