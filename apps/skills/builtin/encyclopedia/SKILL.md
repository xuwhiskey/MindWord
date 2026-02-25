---
name: 百科查询
emoji: "\U0001F4DA"
description: 查询百度百科词条，获取人物、概念、地名等知识
requires:
  - python3
---

使用 Python 查询百度百科词条摘要信息。

### 命令格式

生成一条 `python -c '...'` 命令，抓取百度百科词条的摘要内容。

### 命令模板

```
python -c "
import urllib.request,urllib.parse,json,re
keyword=urllib.parse.quote('查询关键词')
url=f'https://baike.baidu.com/api/openapi/BaikeLemmaCardApi?scope=103&format=json&appid=379020&bk_key={keyword}&bk_length=600'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
if d.get('key'):
    title=d.get('key','')
    desc=d.get('card',{}).get('abstract','') or d.get('abstract','')
    desc=re.sub(r'<[^>]+>','',desc)
    url_link=d.get('url','')
    print(f'【{title}】\n')
    print(desc[:500])
    if url_link:
        print(f'\n详细: {url_link}')
else:
    print('未找到该词条，请换个关键词试试')
"
```

### 示例

- 用户问"什么是人工智能" → 查询关键词 "人工智能"
- 用户问"鲁迅是谁" → 查询关键词 "鲁迅"
- 用户问"帮我查一下长城的资料" → 查询关键词 "长城"
- 用户问"量子计算是什么意思" → 查询关键词 "量子计算"

### 注意事项

- 使用百度百科 OpenAPI 获取词条摘要，免费无需认证
- 查询关键词需要 URL 编码
- 返回结果限制为 600 字左右的摘要，足够了解基本信息
- 如果词条不存在，提示用户换个关键词
- 适合查询人物、地名、概念、术语等知识性内容
