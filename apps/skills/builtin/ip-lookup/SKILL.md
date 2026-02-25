---
name: IP 地址查询
emoji: "\U0001F310"
description: 查询本机或指定 IP 的地理位置、运营商等信息
requires:
  - python3
---

使用 Python 调用免费 IP 查询 API，获取 IP 地址的地理位置和网络信息。

### 命令格式

生成一条 `python -c '...'` 命令，调用 `ip-api.com` 获取 IP 信息。

### 查询本机 IP

```
python -c "import urllib.request,json; r=urllib.request.urlopen('http://ip-api.com/json/?lang=zh-CN&fields=status,message,country,regionName,city,zip,lat,lon,timezone,isp,org,as,query',timeout=10); d=json.loads(r.read().decode('utf-8')); print(f'IP 地址: {d[\"query\"]}\n国家: {d[\"country\"]}\n省份: {d[\"regionName\"]}\n城市: {d[\"city\"]}\n邮编: {d[\"zip\"]}\n经纬度: {d[\"lat\"]}, {d[\"lon\"]}\n时区: {d[\"timezone\"]}\n运营商: {d[\"isp\"]}\n组织: {d[\"org\"]}')"
```

### 查询指定 IP

将 URL 中的路径改为 `http://ip-api.com/json/目标IP?lang=zh-CN&fields=...`

```
python -c "import urllib.request,json; r=urllib.request.urlopen('http://ip-api.com/json/8.8.8.8?lang=zh-CN&fields=status,message,country,regionName,city,zip,lat,lon,timezone,isp,org,as,query',timeout=10); d=json.loads(r.read().decode('utf-8')); print(f'IP 地址: {d[\"query\"]}\n国家: {d[\"country\"]}\n省份: {d[\"regionName\"]}\n城市: {d[\"city\"]}\n邮编: {d[\"zip\"]}\n经纬度: {d[\"lat\"]}, {d[\"lon\"]}\n时区: {d[\"timezone\"]}\n运营商: {d[\"isp\"]}\n组织: {d[\"org\"]}')"
```

### 示例

- 用户问"我的 IP 是什么" → 查询本机 IP
- 用户问"查一下 114.114.114.114 是哪里的" → 查询指定 IP
- 用户问"8.8.8.8 是哪个运营商" → 查询指定 IP

### 注意事项

- ip-api.com 免费版限制每分钟 45 次请求，足够日常使用
- 该 API 返回中文结果（通过 `lang=zh-CN` 参数）
- 如果查询失败（status 不是 success），提示用户 IP 地址可能无效
