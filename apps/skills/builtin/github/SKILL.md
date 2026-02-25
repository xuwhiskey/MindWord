---
name: GitHub 查询
emoji: "\U0001F4BB"
description: 查询 GitHub 仓库信息、Star 数、Issue 和 PR 等
requires:
  - python3
---

使用 Python 调用 GitHub REST API 查询公开仓库信息，无需认证。

### 命令格式

生成一条 `python -c '...'` 命令，调用 GitHub API 获取数据。

### 查看仓库详情

```
python -c "import urllib.request,json; r=urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/用户名/仓库名',headers={'User-Agent':'Mozilla/5.0'}),timeout=10); d=json.loads(r.read().decode('utf-8')); print(f'仓库: {d[\"full_name\"]}\n描述: {d[\"description\"]}\nStar: {d[\"stargazers_count\"]}\nFork: {d[\"forks_count\"]}\nWatch: {d[\"watchers_count\"]}\n语言: {d[\"language\"]}\n创建时间: {d[\"created_at\"]}\n最近更新: {d[\"updated_at\"]}\n主页: {d[\"html_url\"]}')"
```

### 查询最近 Issue

```
python -c "import urllib.request,json; r=urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/用户名/仓库名/issues?state=open&per_page=10',headers={'User-Agent':'Mozilla/5.0'}),timeout=10); issues=json.loads(r.read().decode('utf-8')); [print(f'#{i[\"number\"]} [{i[\"state\"]}] {i[\"title\"]} (by {i[\"user\"][\"login\"]}, {i[\"created_at\"][:10]})') for i in issues]"
```

### 查询最近 PR

```
python -c "import urllib.request,json; r=urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/用户名/仓库名/pulls?state=open&per_page=10',headers={'User-Agent':'Mozilla/5.0'}),timeout=10); prs=json.loads(r.read().decode('utf-8')); [print(f'#{p[\"number\"]} {p[\"title\"]} (by {p[\"user\"][\"login\"]}, {p[\"created_at\"][:10]})') for p in prs]"
```

### 搜索仓库

```
python -c "import urllib.request,json,urllib.parse; q=urllib.parse.quote('搜索关键词'); r=urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/search/repositories?q={q}&sort=stars&per_page=5',headers={'User-Agent':'Mozilla/5.0'}),timeout=10); d=json.loads(r.read().decode('utf-8')); [print(f'{repo[\"full_name\"]} ⭐{repo[\"stargazers_count\"]} - {repo[\"description\"][:60] if repo[\"description\"] else \"无描述\"}') for repo in d.get('items',[])]"
```

### 示例

- 用户问"帮我看看 facebook/react 的 star 数" → 查询仓库详情，用户名=facebook, 仓库名=react
- 用户问"langchain 最近有什么 issue" → 查询 Issue，用户名=langchain-ai, 仓库名=langchain
- 用户问"搜一下 Python 爬虫框架" → 搜索仓库，关键词=python web scraping framework
- 用户问"vue 有多少 star" → 查询仓库详情，用户名=vuejs, 仓库名=core

### 注意事项

- GitHub API 未认证时限制每小时 60 次请求，日常查询足够
- 无需安装任何工具，纯 Python 标准库调用
- 只能查询公开仓库的信息
- 如果用户只提到仓库名没有用户名，需要先搜索确定完整路径
