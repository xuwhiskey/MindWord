---
name: 查询火车票
emoji: '🚂'
description: 用于查询指定出发地到目的地的火车车次信息
requires:
  - python3
---

技能功能概述：此技能允许用户输入出发地和目的地后，查询并返回两地之间的所有可用车次信息。

### 命令格式

生成一条 `python -c '...'` 格式的命令，调用特定API获取火车票信息。假设API地址为 https://api.example.com/train/tickets ，则命令模板如下：

```python
python -c \"
import requests
params = {'from': '出发地', 'to': '目的地'}
response = requests.get('https://api.example.com/train/tickets', params=params)
print(response.json())
\"
```

请将上述模板中的'出发地'和'目的地'替换为实际值。

### 示例

- 用户问题: 查询包头到长春的车次
  - 对应操作: `python -c "import requests; params={'from': '包头', 'to': '长春'}; response=requests.get('https://api.example.com/train/tickets', params=params); print(response.json())"`

- 用户问题: 查看北京到上海的所有列车
  - 对应操作: `python -c "import requests; params={'from': '北京', 'to': '上海'}; response=requests.get('https://api.example.com/train/tickets', params=params); print(response.json())"`

### 注意事项

- 确保已安装requests库 (`pip install requests`)
- API地址仅为示例，请替换为真实可用的服务
- 检查网络连接是否正常
- 不要泄露个人敏感信息