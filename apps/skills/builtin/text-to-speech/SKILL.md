---
name: 文本转语音
emoji: "\U0001F5E3\uFE0F"
description: 将文本转换为语音文件，支持中文和多语言朗读
requires:
  - python3
---

使用 Python 将文本转换为语音音频文件。

### 命令格式

生成一条 `python -c '...'` 命令，使用系统自带 TTS 或 edge-tts 生成语音。

### Windows 系统自带 TTS

Windows 自带 SAPI 语音引擎，无需安装额外依赖：

```
python -c "
import subprocess,os,tempfile
text='要朗读的文本内容'
output=os.path.join(tempfile.gettempdir(),'tts_output.wav')
ps_script=f'''
Add-Type -AssemblyName System.Speech
\$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
\$synth.SetOutputToWaveFile(\"{output}\")
\$synth.Speak(\"{text}\")
\$synth.Dispose()
'''
subprocess.run(['powershell','-Command',ps_script],capture_output=True,timeout=30)
if os.path.exists(output):
    size=os.path.getsize(output)
    print(f'✅ 语音文件已生成: {output} ({size} bytes)')
else:
    print('❌ 生成失败')
"
```

### 使用 edge-tts（推荐，支持中文高质量语音）

需要先安装 edge-tts: `pip install edge-tts`

```
python -c "
import asyncio,tempfile,os
async def tts():
    import edge_tts
    text='要朗读的中文文本'
    voice='zh-CN-XiaoxiaoNeural'
    output=os.path.join(tempfile.gettempdir(),'tts_output.mp3')
    communicate=edge_tts.Communicate(text,voice)
    await communicate.save(output)
    size=os.path.getsize(output)
    print(f'✅ 语音已生成: {output} ({size} bytes)')
    print(f'语音: {voice}')
asyncio.run(tts())
"
```

### edge-tts 可用中文语音

| 语音名称 | 说明 |
|----------|------|
| zh-CN-XiaoxiaoNeural | 晓晓（女声，推荐） |
| zh-CN-YunxiNeural | 云希（男声，推荐） |
| zh-CN-YunyangNeural | 云扬（男声，新闻播报风格） |
| zh-CN-XiaoyiNeural | 晓依（女声，温柔） |
| zh-CN-YunjianNeural | 云健（男声，运动解说风格） |
| zh-TW-HsiaoChenNeural | 曉臻（台湾女声） |
| zh-TW-YunJheNeural | 雲哲（台湾男声） |

### 列出所有可用语音

```
python -c "
import asyncio
async def list_voices():
    import edge_tts
    voices=await edge_tts.list_voices()
    zh=[v for v in voices if v['Locale'].startswith('zh')]
    print('可用中文语音:\n')
    for v in zh:
        print(f'  {v[\"ShortName\"]:30} {v[\"Gender\"]:8} {v[\"Locale\"]}')
asyncio.run(list_voices())
"
```

### 示例

- 用户说"把这段话转成语音：今天天气真好" → 使用 edge-tts 生成
- 用户说"用男声朗读一下这段文字" → 使用 YunxiNeural
- 用户说"帮我生成一个语音文件" → 使用默认 XiaoxiaoNeural
- 用户说"有哪些中文语音可以用" → 列出可用语音

### 注意事项

- Windows 系统可直接使用自带 SAPI 引擎，无需安装
- edge-tts 使用微软 Edge 在线 TTS 服务，质量更高，但需要网络
- edge-tts 需要先 `pip install edge-tts` 安装
- 生成的音频文件保存在系统临时目录
- 优先推荐 edge-tts，效果远优于系统自带 TTS
