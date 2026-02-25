---
name: 技能修复
emoji: "\U0001FA7A"
description: 诊断、优化和修复运行异常的技能，改进其 SKILL.md 配置
requires:
  - python3
---

诊断和修复其他技能的问题。当某个技能不好用时，可以使用此技能来分析问题并自动改进。

### 工作流程

这是一个多步骤技能，建议在**智能体模式**下使用：
1. 列出所有可用技能
2. 读取目标技能的 SKILL.md 内容
3. 分析问题（API 失效、命令模板错误、参数缺失等）
4. 使用 base64 编码写入改进后的 SKILL.md

### 命令格式

生成 `python -c '...'` 命令完成各步骤操作。

### 列出所有技能

```
python -c "
import os, sys
sys.path.append(os.getcwd())
try:
    from apps.skills.skill_loader import get_all_skill_ids, get_all_skills_summary   
    ids = get_all_skill_ids()
    if not ids:
        print('⚠️  未发现可用技能，或 apps/skills/builtin 目录不存在。')
    else:
        print(f'🚀 已发现 {len(ids)} 个有效技能:')
        print('-' * 50)
        # 调用你现有的总结函数，它自带 ID、Emoji、描述和用户示例
        summary = get_all_skills_summary()
        print(summary)
        print('-' * 50)
except ImportError:
    print('❌ 错误: 无法导入 skill_loader。请确保在项目根目录运行此命令，且 apps/skills/skill_loader.py 文件存在。')
except Exception as e:
    print(f'❌ 运行出错: {e}')
"
```

### 读取技能内容

```
python -c "
import os, sys
# 将当前目录加入路径，确保能导入 apps 模块
sys.path.append(os.getcwd())

try:
    from apps.skills.skill_loader import get_all_skills_summary
    summary = get_all_skills_summary()
    if summary:
        print('🚀 已加载技能摘要:\n')
        print(summary)
    else:
        print('⚠️  未发现可用技能。请检查 apps/skills/builtin 目录。')
except ImportError as e:
    print(f'❌ 导入错误: 请确保在项目根目录运行此命令。({e})')
except Exception as e:
    print(f'❌ 运行出错: {e}')
"
```

### 写入修复后的技能（base64 编码）

**重要**: 因为 SKILL.md 内容包含 markdown 代码块、引号等特殊字符，直接嵌入 python -c 会导致转义错误。必须将修复后的完整内容 base64 编码后再写入。

步骤：
1. 编写修复后的完整 SKILL.md 内容
2. 将内容进行 base64 编码
3. 生成以下命令

```
python -c "
import os, base64, shutil, datetime

# --- 配置区 ---
skill_id = '目标技能ID'
b64 = '在这里放入 base64 编码后的完整 SKILL.md 内容'
# --------------

try:
    # 1. 解码内容
    content = base64.b64decode(b64).decode('utf-8')
    
    # 2. 定位路径（基于当前工作目录，适配 Win/Linux）
    base = os.path.join(os.getcwd(), 'apps', 'skills', 'builtin')
    skill_dir = os.path.join(base, skill_id)
    md_path = os.path.join(skill_dir, 'SKILL.md')

    if not os.path.exists(md_path):
        print(f'❌ 错误: 技能 [{skill_id}] 的 SKILL.md 文件不存在，请确认 ID 是否正确。')
        print(f'探测路径: {md_path}')
    else:
        # 3. 备份旧文件
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        bak_path = f'{md_path}.{timestamp}.bak'
        shutil.copy2(md_path, bak_path)
        print(f'📦 已备份旧文件至: {bak_path}')

        # 4. 写入新内容
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 5. 校验写入结果
        with open(md_path, 'r', encoding='utf-8') as f:
            verify = f.read()
            
        if len(verify) == len(content):
            print(f'✅ OK: 技能 [{skill_id}] 已成功修复！')
            print(f'文件位置: {md_path} ({len(content)} 字符)')
        else:
            print(f'⚠️  校验失败: 预期 {len(content)} 字符，实际写入 {len(verify)} 字符。')

except Exception as e:
    print(f'❌ 发生异常: {e}')
"
```

### 诊断常见问题

分析技能内容时，检查以下常见问题：

1. **API 失效** — URL 无法访问、返回格式变更、需要认证
2. **命令模板错误** — 引号转义错误、变量名拼写、语法不完整
3. **缺少错误处理** — 没有 try/except、没有超时设置、没有编码指定
4. **YAML 格式错误** — 缺少必要字段(name/emoji/description/requires)、格式不规范
5. **依赖问题** — 使用了非标准库但 requires 中未声明
6. **输出不友好** — 原始 JSON 未格式化、缺少关键信息提取
7. **安全问题** — 包含危险操作、密码硬编码、未验证输入

### 修复原则

- 修复后保持原技能的核心功能不变
- 优先使用 Python 标准库，减少外部依赖
- 命令模板中必须包含超时和异常处理
- API 优先选择免费、无需认证的替代方案
- 所有文档使用中文
- 写入前**必须先备份**原文件
- **禁止直接在 python -c 中嵌入含引号和代码块的多行文本**，必须用 base64

### 示例

- 用户说"天气技能查不了天气了" → 读取 weather 的 SKILL.md → 检查 API 是否可用 → 修复 API 地址或换用新 API
- 用户说"文件管理技能报错" → 读取 file-manager 的 SKILL.md → 检查命令模板语法 → 修复引号转义等问题
- 用户说"帮我改进一下翻译技能" → 读取 translator 的 SKILL.md → 优化提示词和输出格式 → 写入改进版
- 用户说"看看有哪些技能可以优化" → 列出所有技能 → 逐个检查 → 给出优化建议

### 注意事项

- 写入前会自动备份原文件为 `SKILL.md.bak.时间戳`
- 修复后技能需要重新加载才能生效（重启服务或刷新缓存）
- 不要删除技能目录，只修改 SKILL.md 文件内容
- 如果不确定问题原因，先列出技能并读取内容进行分析，不要盲目修改
- 建议在智能体模式下使用，以便多步骤自动完成诊断和修复
