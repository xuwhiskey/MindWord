---
name: RSS 订阅
emoji: "\U0001F4F0"
description: 订阅和读取 RSS/Atom 源，监控博客、新闻更新
requires:
  - python3
---

使用 Python 解析 RSS/Atom 订阅源，获取最新文章列表。

### 命令格式

生成一条 `python -c '...'` 命令，使用标准库解析 XML 格式的 RSS 源。

### 读取 RSS 源

```
python -c "
import urllib.request,xml.etree.ElementTree as ET
url='RSS源地址'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
r=urllib.request.urlopen(req,timeout=15)
root=ET.fromstring(r.read())
ns={'atom':'http://www.w3.org/2005/Atom'}
items=root.findall('.//item') or root.findall('.//atom:entry',ns)
print(f'=== RSS 订阅: {root.findtext(\".//title\") or root.findtext(\".//atom:title\",namespaces=ns) or \"未知\"} ===\n')
for item in items[:10]:
    title=item.findtext('title') or item.findtext('atom:title',namespaces=ns) or ''
    link=item.findtext('link') or ''
    if not link:
        le=item.find('atom:link',ns)
        link=le.get('href','') if le is not None else ''
    pubdate=item.findtext('pubDate') or item.findtext('atom:updated',namespaces=ns) or ''
    print(f'  {title}')
    if pubdate: print(f'    时间: {pubdate}')
    if link: print(f'    链接: {link}')
    print()
"
```

### 常用中文 RSS 源

- 36氪: `https://36kr.com/feed`
- 少数派: `https://sspai.com/feed`
- 知乎每日精选: `https://www.zhihu.com/rss`
- 阮一峰博客: `https://www.ruanyifeng.com/blog/atom.xml`
- V2EX: `https://www.v2ex.com/index.xml`
- GitHub Trending: `https://github.com/trending.atom`
- CNN 中文: `http://feedmaker.kindle4rss.com/feeds/cnn-china.xml`

### 示例

- 用户问"看看 36氪 最新新闻" → 读取 `https://36kr.com/feed`
- 用户问"阮一峰博客最近写了什么" → 读取 `https://www.ruanyifeng.com/blog/atom.xml`
- 用户问"帮我看看这个 RSS 源" + 给出URL → 读取指定 URL
- 用户问"V2EX 有什么热帖" → 读取 `https://www.v2ex.com/index.xml`

### 注意事项

- 使用 Python 标准库 xml.etree 解析，无需额外依赖
- 同时兼容 RSS 2.0 和 Atom 格式
- 默认返回最新 10 条，用户可要求更多
- 部分网站可能需要特定 User-Agent 或有反爬机制
