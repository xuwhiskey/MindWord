---
name: 文本翻译
emoji: "\U0001F30D"
description: 中英文互译及多语言翻译，支持自动检测源语言
requires:
  - python3
---

使用 Python 调用免费翻译 API 进行文本翻译。

### 命令格式

生成一条 `python -c '...'` 命令，调用 MyMemory 翻译 API。

### 语言代码

- zh: 中文, en: 英文, ja: 日文, ko: 韩文, fr: 法文
- de: 德文, es: 西班牙文, ru: 俄文, ar: 阿拉伯文, pt: 葡萄牙文
- it: 意大利文, th: 泰文, vi: 越南文

### 中译英

```
python -c "import urllib.request,urllib.parse,json; q=urllib.parse.quote('要翻译的中文文本'); r=urllib.request.urlopen(f'https://api.mymemory.translated.net/get?q={q}&langpair=zh|en',timeout=15); d=json.loads(r.read().decode('utf-8')); t=d['responseData']['translatedText']; print(f'原文: 要翻译的中文文本\n译文: {t}')"
```

### 英译中

```
python -c "import urllib.request,urllib.parse,json; q=urllib.parse.quote('Hello, how are you?'); r=urllib.request.urlopen(f'https://api.mymemory.translated.net/get?q={q}&langpair=en|zh',timeout=15); d=json.loads(r.read().decode('utf-8')); t=d['responseData']['translatedText']; print(f'原文: Hello, how are you?\n译文: {t}')"
```

### 其他语言对

修改 `langpair` 参数即可，格式为 `源语言|目标语言`：

```
python -c "import urllib.request,urllib.parse,json; q=urllib.parse.quote('こんにちは'); r=urllib.request.urlopen(f'https://api.mymemory.translated.net/get?q={q}&langpair=ja|zh',timeout=15); d=json.loads(r.read().decode('utf-8')); t=d['responseData']['translatedText']; print(f'原文: こんにちは\n译文: {t}')"
```

### 示例

- 用户问"帮我翻译 Hello World" → 英译中，langpair=en|zh
- 用户问"'你好世界'用英语怎么说" → 中译英，langpair=zh|en
- 用户问"把这段日语翻译成中文：おはよう" → 日译中，langpair=ja|zh
- 用户问"翻译成法语：谢谢" → 中译法，langpair=zh|fr

### 注意事项

- MyMemory 翻译 API 免费版每天限制 5000 字符，日常使用足够
- 无需 API Key，直接调用
- 翻译文本需要 URL 编码（使用 urllib.parse.quote）
- 如果用户没有指定目标语言，默认中文文本翻译为英文，其他语言翻译为中文
- 长文本建议分段翻译
