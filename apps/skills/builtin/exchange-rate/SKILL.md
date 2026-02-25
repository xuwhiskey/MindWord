---
name: 汇率查询
emoji: "\U0001F4B1"
description: 查询实时货币汇率，支持人民币与全球主要货币的换算
requires:
  - python3
---

使用 Python 调用免费汇率 API，查询实时货币汇率并进行换算。

### 命令格式

生成一条 `python -c '...'` 命令，调用 `open.er-api.com` 获取汇率数据。

### 常用货币代码

- CNY: 人民币, USD: 美元, EUR: 欧元, GBP: 英镑, JPY: 日元
- KRW: 韩元, HKD: 港币, TWD: 新台币, SGD: 新加坡元, AUD: 澳元
- CAD: 加拿大元, CHF: 瑞士法郎, RUB: 俄罗斯卢布, THB: 泰铢, MYR: 马来西亚林吉特

### 查询某货币对人民币的汇率

```
python -c "import urllib.request,json; r=urllib.request.urlopen('https://open.er-api.com/v6/latest/USD',timeout=10); d=json.loads(r.read().decode('utf-8')); cny=d['rates']['CNY']; print(f'基准货币: USD (美元)\n更新时间: {d[\"time_last_update_utc\"]}\n\n主要汇率 (1 USD = ?):\n  人民币 CNY: {cny}\n  欧元 EUR: {d[\"rates\"][\"EUR\"]}\n  英镑 GBP: {d[\"rates\"][\"GBP\"]}\n  日元 JPY: {d[\"rates\"][\"JPY\"]}\n  港币 HKD: {d[\"rates\"][\"HKD\"]}\n  韩元 KRW: {d[\"rates\"][\"KRW\"]}')"
```

### 货币换算

将基准货币改为用户指定的货币代码，例如查询 1 人民币等于多少其他货币：

```
python -c "import urllib.request,json; r=urllib.request.urlopen('https://open.er-api.com/v6/latest/CNY',timeout=10); d=json.loads(r.read().decode('utf-8')); print(f'基准: 1 CNY (人民币)\n\n  美元 USD: {d[\"rates\"][\"USD\"]}\n  欧元 EUR: {d[\"rates\"][\"EUR\"]}\n  英镑 GBP: {d[\"rates\"][\"GBP\"]}\n  日元 JPY: {d[\"rates\"][\"JPY\"]}\n  港币 HKD: {d[\"rates\"][\"HKD\"]}\n  韩元 KRW: {d[\"rates\"][\"KRW\"]}')"
```

### 金额换算

如果用户要换算具体金额，在输出中进行乘法计算：

```
python -c "import urllib.request,json; amt=100; r=urllib.request.urlopen('https://open.er-api.com/v6/latest/USD',timeout=10); d=json.loads(r.read().decode('utf-8')); cny=d['rates']['CNY']; print(f'{amt} USD = {amt*cny:.2f} CNY (人民币)')"
```

### 示例

- 用户问"今天美元汇率多少" → 查询 USD 对 CNY 的汇率
- 用户问"100 美元等于多少人民币" → 换算具体金额
- 用户问"日元对人民币汇率" → 查询 JPY 对 CNY
- 用户问"1000 人民币能换多少欧元" → 以 CNY 为基准查询 EUR

### 注意事项

- open.er-api.com 免费版每天更新一次汇率，数据来源可靠
- 无需 API Key，直接调用
- 如果用户提到的货币不在常用列表中，使用标准 ISO 4217 货币代码查询
