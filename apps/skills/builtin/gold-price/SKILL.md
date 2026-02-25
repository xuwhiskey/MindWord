---
name: 金价查询
emoji: '💰'
description: 查询当前每克黄金的价格
requires:
  - python3
---

技能功能概述：此技能用于查询当前每克黄金的价格。

### 命令格式

生成一条 `python -c '...'` 命令，使用 requests 库从指定 API 获取金价信息并输出。

### 命令模板

```python
import requests
response = requests.get('https://api.example.com/gold-price')
print(response.json()['price_per_gram'])
```

### 示例

- 用户问题: 金价每克多少钱？
  - 对应操作: 查询当前每克黄金的价格并输出。

### 注意事项

- 依赖 requests 库，请确保已安装。
- API 地址和响应格式可能需要根据实际情况调整。
- 确保 API 的稳定性和安全性。