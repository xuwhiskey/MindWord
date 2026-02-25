---
name: 技能创建
emoji: "\U0001F6E0\uFE0F"
description: 指导创建新的自动技能，生成符合规范的 SKILL.md 文件
requires:
  - python3
---

根据用户需求创建新的技能 SKILL.md 文件，遵循标准格式。

### 命令格式

生成一条 `python -c '...'` 命令，使用 **base64 编码** 将 SKILL.md 内容写入指定目录。

**重要**: 因为 SKILL.md 内容包含 markdown 代码块、引号等特殊字符，直接嵌入 python -c 会导致转义问题。所以必须先将完整内容 base64 编码，再在命令中解码写入。

### SKILL.md 标准格式

```markdown
---
name: 技能名称（中文）
emoji: "表情符号"
description: 一句话描述技能功能
requires:
  - python3
---

技能功能概述。

### 命令格式

描述如何生成命令。

### 命令模板

（一个或多个命令模板，用代码块包裹）

### 示例

（列出 3-5 个用户问题 → 对应操作的映射）

### 注意事项

（限制、依赖、安全提示等）
```

### 创建技能的命令模板

你需要：

构思完整的 SKILL.md 内容
将内容填入下方模板的 content = r'''...''' 中间
确保内容中不要包含连续的三个单引号 (''')，否则会截断字符串

```
python -c "
import os
skill_id = '技能目录名'

# -------------------------------------------------
# 使用 r''' 包裹完整内容，无需转义
# -------------------------------------------------
content = r'''
---
name: 技能名称
emoji: '🚀'
description: 技能描述
requires:
  - python3
---

这里是 Markdown 正文内容...
'''
# -------------------------------------------------

try:
    # 路径处理 (兼容 Windows/Linux)
    base = os.path.join(os.getcwd(), 'apps', 'skills', 'builtin')
    skill_dir = os.path.join(base, skill_id)
    os.makedirs(skill_dir, exist_ok=True)
    
    path = os.path.join(skill_dir, 'SKILL.md')
    
    # 写入文件
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content.strip()) # 去除首尾多余空行
        
    if os.path.exists(path) and os.path.getsize(path) > 0:
        print(f'✅ 成功: 技能已创建于 {path}')
    else:
        print('❌ 错误: 文件创建失败或为空')
        
except Exception as e:
    print(f'❌ 运行时错误: {e}')
"
```




### 创建规范

1. **目录名**: 英文小写，单词用连字符分隔（如 `my-skill`）
2. **YAML 头部**: 必须包含 name、emoji、description、requires 字段
3. **命令格式**: 所有命令必须是 `python -c '...'` 格式
4. **API 选择**: 优先使用免费、无需认证的 API
5. **内容包裹**: 必须使用 r''' (开始) 和 ''' (结束) 包裹 Markdown 内容。这允许内容中包含换行符、双引号 " 和 markdown 代码块的反引号 `。
6. **路径处理**: 使用 os.getcwd() 确保在当前项目根目录下执行。



### 示例

- 用户说"帮我创建一个查询快递的技能" → 创建 express-tracking 技能
- 用户说"我想添加一个星座运势查询" → 创建 horoscope 技能
- 用户说"做一个 Markdown 转 HTML 的技能" → 创建 md-converter 技能

### 注意事项

- 技能创建后会自动被 skill_loader 扫描发现
- 确保 SKILL.md 的 YAML 头部格式正确（以 `---` 开头和结尾）
- 建议先在本地测试命令模板确保可执行
- 新技能创建后可在工作流技能节点的下拉列表中选择
