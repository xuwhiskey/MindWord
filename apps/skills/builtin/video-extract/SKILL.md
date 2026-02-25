---
name: 视频帧提取
emoji: "\U0001F39E\uFE0F"
description: 从视频中截取画面帧或生成缩略图（需要 ffmpeg）
requires:
  - python3
  - ffmpeg
---

使用 Python 调用 ffmpeg 从视频中提取帧画面或生成缩略图。

### 命令格式

生成一条 `python -c '...'` 命令，调用 ffmpeg 处理视频。

### 提取指定时间点的帧

```
python -c "
import subprocess,os,tempfile
video='视频文件路径'
timestamp='00:00:10'
output=os.path.join(tempfile.gettempdir(),'frame.jpg')
r=subprocess.run(['ffmpeg','-y','-ss',timestamp,'-i',video,'-frames:v','1','-q:v','2',output],capture_output=True,text=True,timeout=30)
if os.path.exists(output):
    size=os.path.getsize(output)
    print(f'✅ 帧已提取: {output} ({size} bytes)')
    print(f'时间点: {timestamp}')
else:
    print(f'❌ 提取失败: {r.stderr[:300]}')
"
```

### 提取第一帧

```
python -c "
import subprocess,os,tempfile
video='视频文件路径'
output=os.path.join(tempfile.gettempdir(),'first_frame.jpg')
r=subprocess.run(['ffmpeg','-y','-i',video,'-frames:v','1','-q:v','2',output],capture_output=True,text=True,timeout=30)
if os.path.exists(output):
    print(f'✅ 第一帧已提取: {output} ({os.path.getsize(output)} bytes)')
else:
    print(f'❌ 提取失败: {r.stderr[:300]}')
"
```

### 每隔 N 秒提取一帧

```
python -c "
import subprocess,os,tempfile
video='视频文件路径'
interval=5
out_dir=os.path.join(tempfile.gettempdir(),'frames')
os.makedirs(out_dir,exist_ok=True)
r=subprocess.run(['ffmpeg','-y','-i',video,'-vf',f'fps=1/{interval}','-q:v','2',os.path.join(out_dir,'frame_%04d.jpg')],capture_output=True,text=True,timeout=120)
files=[f for f in os.listdir(out_dir) if f.startswith('frame_')]
print(f'✅ 提取了 {len(files)} 帧 (每 {interval} 秒一帧)')
print(f'保存目录: {out_dir}')
for f in sorted(files)[:10]:
    print(f'  {f} ({os.path.getsize(os.path.join(out_dir,f))} bytes)')
if len(files)>10: print(f'  ... 共 {len(files)} 个文件')
"
```

### 获取视频信息

```
python -c "
import subprocess,json
video='视频文件路径'
r=subprocess.run(['ffprobe','-v','quiet','-print_format','json','-show_format','-show_streams',video],capture_output=True,text=True,timeout=15)
d=json.loads(r.stdout)
fmt=d.get('format',{})
print(f'文件: {fmt.get(\"filename\",\"\")}')
print(f'格式: {fmt.get(\"format_long_name\",\"\")}')
print(f'时长: {float(fmt.get(\"duration\",0)):.1f} 秒')
print(f'大小: {int(fmt.get(\"size\",0))/1024/1024:.1f} MB')
for s in d.get('streams',[]):
    if s.get('codec_type')=='video':
        print(f'视频: {s.get(\"codec_name\",\"\")} {s.get(\"width\",\"\")}x{s.get(\"height\",\"\")} {s.get(\"r_frame_rate\",\"\")}fps')
    elif s.get('codec_type')=='audio':
        print(f'音频: {s.get(\"codec_name\",\"\")} {s.get(\"sample_rate\",\"\")}Hz')
"
```

### 截取视频片段

```
python -c "
import subprocess,os,tempfile
video='视频文件路径'
start='00:00:30'
duration='10'
output=os.path.join(tempfile.gettempdir(),'clip.mp4')
r=subprocess.run(['ffmpeg','-y','-ss',start,'-i',video,'-t',duration,'-c','copy',output],capture_output=True,text=True,timeout=60)
if os.path.exists(output):
    print(f'✅ 片段已截取: {output} ({os.path.getsize(output)/1024/1024:.1f} MB)')
    print(f'起始: {start}, 时长: {duration}秒')
else:
    print(f'❌ 截取失败: {r.stderr[:300]}')
"
```

### 示例

- 用户说"帮我从视频第10秒截个图" → 提取指定时间点的帧
- 用户说"取这个视频的第一帧" → 提取第一帧
- 用户说"每5秒截一帧" → 每隔 N 秒提取
- 用户说"看看这个视频的信息" → 获取视频信息
- 用户说"截取视频30秒到40秒的片段" → 截取视频片段

### 注意事项

- 需要系统已安装 ffmpeg（可通过 `ffmpeg -version` 检查）
- Windows 安装 ffmpeg: 下载后将 bin 目录添加到 PATH
- Linux 安装: `apt install ffmpeg` 或 `yum install ffmpeg`
- 提取的帧保存在系统临时目录
- 处理大视频文件可能需要较长时间
