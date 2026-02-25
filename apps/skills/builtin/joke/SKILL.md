---
name: 笑话段子
emoji: "\U0001F602"
description: 随机获取笑话和段子，支持多种类型
requires:
  - python3
---

使用 Python 获取随机笑话和段子。

### 命令格式

生成一条 `python -c '...'` 命令获取笑话。

### 随机笑话

```
python -c "
import urllib.request,json
url='https://v2.jokeapi.dev/joke/Any?lang=zh&type=single&amount=3'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
if 'jokes' in d:
    for i,j in enumerate(d['jokes'],1):
        print(f'【笑话 {i}】')
        print(j.get('joke',''))
        print()
elif 'joke' in d:
    print(d['joke'])
else:
    print('暂时获取不到笑话，换个时间再试吧！')
"
```

### 问答式笑话

```
python -c "
import urllib.request,json
url='https://v2.jokeapi.dev/joke/Any?lang=zh&type=twopart&amount=3'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
if 'jokes' in d:
    for i,j in enumerate(d['jokes'],1):
        print(f'【笑话 {i}】')
        print(f'问: {j.get(\"setup\",\"\")}')
        print(f'答: {j.get(\"delivery\",\"\")}')
        print()
elif 'setup' in d:
    print(f'问: {d[\"setup\"]}')
    print(f'答: {d[\"delivery\"]}')
"
```

### 备用方案（纯中文笑话）

如果上面的 API 不可用，使用备用方案：

```
python -c "
import urllib.request,json
url='https://api.vvhan.com/api/joke'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
r=urllib.request.urlopen(req,timeout=10)
text=r.read().decode('utf-8')
try:
    d=json.loads(text)
    if isinstance(d,dict):
        print(d.get('data',d.get('joke',text)))
    else:
        print(text)
except:
    print(text)
"
```

### 示例

- 用户说"讲个笑话" → 获取随机笑话
- 用户说"来个段子" → 获取随机笑话
- 用户说"说个好笑的" → 获取随机笑话
- 用户说"讲 3 个笑话" → 获取多个笑话

### 注意事项

- JokeAPI v2 支持中文（lang=zh），优先使用
- 笑话内容可能不一定全是中文，如果获取到英文笑话也可以翻译后展示
- 备用方案使用 vvhan API，作为兜底
