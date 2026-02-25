---
name: 对话历史记忆
emoji: '🧠'
description: 记住并加载之前的对话内容，用于上下文引用
requires:
  - python3
---

这个工具允许MindWord记住之前的对话内容，以便在后续会话中引用上下文。它有两个功能：`save`用于保存新的对话记录，`load`用于加载之前的所有对话记录。

### 命令格式

使用以下命令调用该技能：

- **保存对话**：`python -c \"...\" save \"<用户输入>\" \"<助手回复>\"`
- **加载对话**：`python -c \"...\" load`

所有对话将被存储在本地JSON文件中，路径为 `apps/skills/builtin/dialogue-history/history.json`。

### 命令模板

```bash
# 保存一条对话
python -c '
import sys, json, os; 
data_dir = os.path.join(\"apps\", \"skills\", \"builtin\", \"dialogue-history\"); 
os.makedirs(data_dir, exist_ok=True); 
history_path = os.path.join(data_dir, \"history.json\"); 
history = [] if not os.path.exists(history_path) else json.load(open(history_path, encoding=\"utf-8\")); 
history.append({\"user\": sys.argv[2], \"assistant\": sys.argv[3]}); 
json.dump(history, open(history_path, \"w\", encoding=\"utf-8\"), ensure_ascii=False, indent=2); 
print(\"✅ 已保存对话\")' save \"用户消息\" \"助手回复\"

# 加载所有对话
python -c '
import json, os; 
history_path = os.path.join(\"apps\", \"skills\", \"builtin\", \"dialogue-history\", \"history.json\"); 
if os.path.exists(history_path): 
    history = json.load(open(history_path, encoding=\"utf-8\")); 
    for msg in history: 
        print(f\"👤 用户: {msg[\\\"user\\\"]}\\n🤖 助手: {msg[\\\"assistant\\\"]}\\n\"); 
else: 
    print(\"📭 尚无对话记录\")
' load
```

### 示例

1. 用户说“你好” → 助手回复“你好呀！”  
   → 调用 `save \"你好\" \"你好呀！\"`

2. 用户问“刚才我说了什么？”  
   → 调用 `load` 并返回历史对话

3. 多轮对话后，系统可基于完整上下文生成更连贯的回复

### 注意事项

- 所有数据仅保存在本地，不会上传至任何服务器
- 对话历史以明文JSON格式存储，请注意隐私保护
- 若需清空历史，请手动删除 `history.json` 文件
- 不支持多用户隔离，所有对话共用同一历史记录