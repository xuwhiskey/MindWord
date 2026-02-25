---
name: GIF 搜索
emoji: "\U0001F3AC"
description: 搜索 GIF 动图和表情包，支持 Tenor 搜索引擎
requires:
  - python3
---

使用 Python 调用 Tenor GIF 搜索 API，查找 GIF 动图和表情包。

### 命令格式

生成一条 `python -c '...'` 命令，调用 Tenor API 搜索 GIF。

### 搜索 GIF

```
python -c "
import urllib.request,urllib.parse,json
query=urllib.parse.quote('搜索关键词')
url=f'https://tenor.googleapis.com/v2/search?q={query}&key=AIzaSyAyimkuYQYF_FXVALexPuGQctUWRURdCYQ&limit=5&media_filter=gif&contentfilter=medium'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
results=d.get('results',[])
if not results:
    print('未找到相关 GIF')
else:
    print(f'找到 {len(results)} 个 GIF:\n')
    for i,g in enumerate(results,1):
        title=g.get('content_description','无描述')
        gif_url=g.get('media_formats',{}).get('gif',{}).get('url','')
        preview=g.get('media_formats',{}).get('tinygif',{}).get('url','')
        print(f'{i}. {title}')
        print(f'   GIF: {gif_url}')
        if preview: print(f'   预览: {preview}')
        print()
"
```

### 获取热门 GIF

```
python -c "
import urllib.request,json
url='https://tenor.googleapis.com/v2/featured?key=AIzaSyAyimkuYQYF_FXVALexPuGQctUWRURdCYQ&limit=5&media_filter=gif&contentfilter=medium'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
for i,g in enumerate(d.get('results',[]),1):
    title=g.get('content_description','')
    gif_url=g.get('media_formats',{}).get('gif',{}).get('url','')
    print(f'{i}. {title}')
    print(f'   {gif_url}\n')
"
```

### 示例

- 用户说"搜一个猫咪 GIF" → 搜索关键词 "cat"
- 用户说"找个开心的表情包" → 搜索关键词 "happy"
- 用户说"给我一个鼓掌的动图" → 搜索关键词 "applause clap"
- 用户说"看看现在流行什么 GIF" → 获取热门 GIF

### 注意事项

- 使用 Tenor 公开 API Key（Google 提供的演示 Key）
- 搜索关键词建议使用英文以获得更多结果，中文关键词也支持
- 返回结果包含 GIF 链接，可直接在浏览器或聊天中打开
- `contentfilter=medium` 已过滤不适当内容
- 如需下载 GIF，可用 Python 的 urllib 保存到本地
