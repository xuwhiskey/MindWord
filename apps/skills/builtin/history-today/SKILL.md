---
name: 历史上的今天
emoji: "\U0001F4C5"
description: 查询历史上今天发生的重大事件
requires:
  - python3
---

使用 Python 查询历史上今天发生的大事件。

### 命令格式

生成一条 `python -c '...'` 命令，调用百度百科历史上的今天 API。

### 命令模板

```
python -c "
import urllib.request,json,datetime
today=datetime.date.today()
month=f'{today.month:02d}'
day=f'{today.day:02d}'
url=f'https://baike.baidu.com/cms/home/eventsOnHistory/{month}.json'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
key=f'{month}{day}'
events=d.get(key,[])
print(f'=== 历史上的 {today.month}月{today.day}日 ===\n')
for e in events[:10]:
    year=e.get('year','')
    title=e.get('title','')
    desc=e.get('desc','').replace('<br>','').replace('<br/>','')
    print(f'{year}年 - {title}')
    if desc and desc!=title:
        print(f'  {desc[:100]}')
    print()
"
```

### 查询指定日期

如果用户询问某个特定日期的历史事件，修改 month 和 day 的值：

```
python -c "
import urllib.request,json
month='07'
day='04'
url=f'https://baike.baidu.com/cms/home/eventsOnHistory/{month}.json'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
r=urllib.request.urlopen(req,timeout=10)
d=json.loads(r.read().decode('utf-8'))
key=f'{month}{day}'
events=d.get(key,[])
print(f'=== 历史上的 {int(month)}月{int(day)}日 ===\n')
for e in events[:10]:
    year=e.get('year','')
    title=e.get('title','')
    print(f'{year}年 - {title}')
    print()
"
```

### 示例

- 用户问"历史上的今天发生了什么" → 查询今天日期
- 用户问"7月4日历史上有什么大事" → 查询指定日期 month=07, day=04
- 用户问"今天是什么纪念日" → 查询今天日期

### 注意事项

- 数据来源为百度百科，内容以中国历史和世界大事为主
- 默认返回前 10 条事件，如果用户想看更多可以增加数量
- 日期格式为两位数月份和日期（如 01, 02, ...）
