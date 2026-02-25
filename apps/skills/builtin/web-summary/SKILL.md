---
name: 网页摘要
emoji: "\U0001F310"
description: Fetch and summarize web page content. 获取网页内容并生成摘要，支持提取网页标题、正文、关键信息。
requires:
  - python3
  - curl
---

## 网页摘要

### 概述
获取指定 URL 的网页内容，提取正文并生成摘要。适用于快速了解网页内容、提取关键信息等场景。

### 使用场景
- 用户: "帮我看看这个网页讲了什么 https://example.com" -> 获取并总结网页内容
- 用户: "总结一下这篇文章 URL" -> 获取网页并生成摘要
- 用户: "这个链接是什么内容" -> 获取并描述网页内容

### 执行指南

#### 使用 curl 获取网页
```bash
curl -s -L --max-time 15 -H "User-Agent: Mozilla/5.0" "{URL}" | python -c "
import sys, re
html = sys.stdin.read()
# 移除 script 和 style 标签
html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
# 移除 HTML 标签
text = re.sub(r'<[^>]+>', ' ', html)
# 清理空白
text = re.sub(r'\s+', ' ', text).strip()
# 截取前 3000 字符
print(text[:3000])
"
```

#### 使用 Python 获取（更可靠）
```bash
python -c "
import urllib.request, re
url = '{URL}'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
resp = urllib.request.urlopen(req, timeout=15)
html = resp.read().decode('utf-8', errors='replace')
# 提取 title
title = re.search(r'<title[^>]*>(.*?)</title>', html, re.DOTALL)
if title:
    print(f'标题: {title.group(1).strip()}')
# 移除 script/style
html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
text = re.sub(r'<[^>]+>', ' ', html)
text = re.sub(r'\s+', ' ', text).strip()
print(f'内容摘要（前2000字）:')
print(text[:2000])
"
```

### 注意事项
- 部分网站可能有反爬虫机制，导致获取失败
- 动态渲染的 SPA 页面可能只能获取到空壳 HTML
- 超时时间设为 15 秒，避免长时间等待
- 对于需要登录的页面无法获取内容
