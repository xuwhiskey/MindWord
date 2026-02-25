---
name: 天气查询
emoji: "\U0001F324"
description: Query weather information for any city using wttr.in API. 查询任意城市的天气信息，包括温度、湿度、风速、天气状况等。
requires:
  - curl
---

## 天气查询

### 概述
通过 wttr.in 免费天气 API 查询指定城市的天气信息。支持中文城市名和英文城市名。

### 使用场景
- 用户: "今天天气怎么样" -> 查询当前所在城市天气
- 用户: "上海天气" -> 查询上海的天气
- 用户: "北京明天会下雨吗" -> 查询北京的天气预报
- 用户: "东京的气温是多少" -> 查询东京的气温
- 用户: "纽约未来三天天气" -> 查询纽约的天气预报

### 执行指南

#### 基本查询（简洁格式）
```bash
curl -s "https://wttr.in/{城市名}?format=%C+%t+%h+%w&lang=zh"
```
- `%C` = 天气状况（如 晴、多云、雨）
- `%t` = 温度
- `%h` = 湿度
- `%w` = 风速

#### 详细查询（含预报）
```bash
curl -s "https://wttr.in/{城市名}?format=j1&lang=zh"
```
返回 JSON 格式的详细天气数据，包含：
- current_condition: 当前天气
- weather: 未来3天预报

#### 中文城市名映射
常见城市名直接使用拼音：
- 北京 → Beijing
- 上海 → Shanghai
- 广州 → Guangzhou
- 深圳 → Shenzhen
- 杭州 → Hangzhou
- 成都 → Chengdu
- 武汉 → Wuhan
- 南京 → Nanjing
- 西安 → Xian
- 重庆 → Chongqing

如果用户没有指定城市，默认查询 "Beijing"。

#### 使用 Python 查询（更可靠）
```bash
python -c "
import urllib.request, json
url = 'https://wttr.in/{城市拼音}?format=j1&lang=zh'
req = urllib.request.Request(url, headers={'User-Agent': 'curl/7.0'})
resp = urllib.request.urlopen(req, timeout=10)
data = json.loads(resp.read().decode('utf-8'))
cur = data['current_condition'][0]
print(f'天气: {cur.get(\"lang_zh\", [{}])[0].get(\"value\", cur.get(\"weatherDesc\", [{}])[0].get(\"value\", \"\"))}')
print(f'温度: {cur[\"temp_C\"]}°C (体感 {cur[\"FeelsLikeC\"]}°C)')
print(f'湿度: {cur[\"humidity\"]}%')
print(f'风速: {cur[\"windspeedKmph\"]} km/h {cur[\"winddir16Point\"]}')
print(f'能见度: {cur[\"visibility\"]} km')
"
```

### 注意事项
- wttr.in 是免费服务，可能偶尔不可用
- 请求频率不要过高，建议间隔至少 1 秒
- 如果 curl 被防火墙拦截，使用 Python urllib 替代方案
- 城市名使用拼音或英文名称效果最佳
