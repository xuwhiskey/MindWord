---
name: 日志分析
emoji: "\U0001F4DC"
description: 专门针对 MindWord 系统日志的搜索、实时查看与错误统计工具
requires:
  - python3
---

针对 `logs/` 目录下的系统日志进行分析。支持查看实时日志、搜索关键词（自动包含历史轮转日志）以及错误统计。

### 默认配置
- **日志目录**: `./logs`
- **活跃日志**: `mindword.log`
- **轮转格式**: `mindword.log.YYYY-MM-DD`

### 命令格式

生成一条 `python -c '...'` 命令搜索日志文件。

### 查看实时日志 (Tail)
查看当前活跃日志的最后 N 行，用于排查刚发生的问题。
```
python -c "
import os, collections
n = 50
log_file = os.path.join('logs', 'mindword.log')
if not os.path.exists(log_file):
    print(f'❌ 日志文件不存在: {log_file}')
else:
    print(f'📄 正在读取: {log_file} (最后 {n} 行)\n')
    try:
        with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
            last_lines = collections.deque(f, maxlen=n)
            for line in last_lines:
                print(line.rstrip())
    except Exception as e:
        print(f'❌ 读取失败: {e}')
"
```

### 全局关键词搜索 (含历史备份)
在 logs/ 目录下搜索所有 mindword.log* 文件（包括历史备份），按时间倒序排列。
```
python -c "
import os, glob
keyword = '搜索关键词'
log_dir = 'logs'
# 获取所有相关日志文件，按修改时间倒序
files = sorted(glob.glob(os.path.join(log_dir, 'mindword.log*')), key=os.path.getmtime, reverse=True)
total_matches = 0
print(f'🔍 在 {len(files)} 个文件中搜索 \"{keyword}\":\n')

for lf in files:
    matches = []
    try:
        with open(lf, 'r', encoding='utf-8', errors='replace') as f:
            for i, line in enumerate(f, 1):
                if keyword.lower() in line.lower():
                    matches.append(f'{i}: {line.strip()}')
        if matches:
            print(f'📂 {os.path.basename(lf)} ({len(matches)} 条):')
            # 每个文件只显示前 10 条匹配
            for m in matches[:10]:
                print(f'  {m[:150]}...') 
            if len(matches) > 10:
                print(f'  ... 还有 {len(matches)-10} 条')
            total_matches += len(matches)
            print('')
    except Exception:
        pass

if total_matches == 0:
    print('⚠️ 未找到匹配内容')
else:
    print(f'✅ 总计发现 {total_matches} 条匹配记录')
"
```

### 错误与警告统计
统计所有日志文件中 ERROR 和 WARNING 的出现次数，并展示最近的 5 条错误详情。
```
python -c "
import os, glob
log_dir = 'logs'
files = glob.glob(os.path.join(log_dir, 'mindword.log*'))
stats = {'ERROR': 0, 'WARNING': 0, 'CRITICAL': 0}
recent_errors = []

for lf in sorted(files, key=os.path.getmtime): # 按时间正序读取以获取最新的在最后
    try:
        with open(lf, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                upper_line = line.upper()
                for level in stats.keys():
                    if f' - {level} - ' in upper_line:
                        stats[level] += 1
                        if level in ('ERROR', 'CRITICAL'):
                            recent_errors.append(f'[{os.path.basename(lf)}] {line.strip()}')
    except: continue

print('📊 日志级别统计 (全量日志):')
for k, v in stats.items():
    print(f'  {k:<10}: {v}')

if recent_errors:
    print('\n🔥 最近 5 条严重错误:')
    for err in recent_errors[-5:]:
        print(f'  {err[:200]}')
else:
    print('\n✅未发现严重错误记录')
"
```


### 示例

-用户: "系统报错了吗" -> 执行 错误与警告统计
-用户: "查一下日志里有没有 Database 错误" -> 执行 全局关键词搜索 (关键词="Database")
-用户: "看看刚才发生了什么" -> 执行 查看实时日志

### 注意事项

- 所有操作只读，不会修改日志文件
- 默认依赖 logs/ 目录结构。
- 搜索操作包含历史轮转文件（如 mindword.log.2023-10-27）。
- 支持 UTF-8 编码，遇到编码错误会自动替换
- 使用 Python 标准库，无需额外依赖
