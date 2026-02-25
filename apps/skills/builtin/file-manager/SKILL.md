---
name: 文件管理
emoji: "\U0001F4C2"
description: 文件搜索、目录浏览、文件内容读取和基本文件操作
requires:
  - python3
---

使用 Python 进行文件管理操作，包括搜索、浏览、读取等。

### 命令格式

生成一条 `python -c '...'` 命令执行文件操作。

### 列出目录内容

```
python -c "
import os,datetime
path='.'
files=os.listdir(path)
print(f'路径: {os.path.abspath(path)}\n总数: {len(files)}\n')
for n in sorted(files):
    p=os.path.join(path,n)
    if os.path.isdir(p):
        print(f'{n}/')
    else:
        sz=os.path.getsize(p)
        t=datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M')
        unit='B'
        for u in ['KB','MB','GB']:
            if sz<1024: break
            sz/=1024; unit=u
        print(f'{n} ({sz:.1f}{unit}, {t})')
"
```

### 搜索文件

```
python -c "
import os
root_dir='.'
key='关键词'
res=[]
for r,d,f in os.walk(root_dir):
    for n in f:
        if key.lower() in n.lower():
            res.append(os.path.join(r,n))
    if len(res)>=20: break
print(f'在 {root_dir} 搜索 \"{key}\":')
if not res: print('未找到文件')
else:
    for f in res[:20]:
        print(f'  {f} ({os.path.getsize(f)} bytes)')
    if len(res)>=20: print('... 结果超过20条，仅显示前20条')
"
```

### 按扩展名搜索

```
python -c "
import os
path='.'
ext='.py'
ign=['.git','__pycache__','node_modules','venv']
res=[]
for r,ds,fs in os.walk(path):
    ds[:]=[d for d in ds if not d.startswith('.') and d not in ign]
    for f in fs:
        if f.endswith(ext):
            res.append(os.path.join(r,f))
    if len(res)>=30: break
print(f'找到 {ext} 文件 ({len(res)}个):')
for f in res[:30]:
    print(f'  {f}')
"
```

### 读取文件内容

```
python -c "
file='文件路径.txt'
try:
    with open(file,'r',encoding='utf-8',errors='ignore') as f:
        print(f'读取文件: {file}\n')
        for i,line in enumerate(f):
            if i>=50:
                print(f'\n... 剩余内容未显示 (共 {i} + 行)')
                break
            print(f'{i+1:02} | {line.rstrip()}')
except Exception as e:
    print(f'错误: {e}')
"
```

### 统计目录大小

```
python -c "
import os
path='.'
size=0; fc=0; dc=0
for r,ds,fs in os.walk(path):
    dc+=len(ds)
    for f in fs:
        try:
            size+=os.path.getsize(os.path.join(r,f))
            fc+=1
        except: pass
unit='B'
for u in ['KB','MB','GB']:
    if size<1024: break
    size/=1024; unit=u
print(f'目录: {os.path.abspath(path)}')
print(f'大小: {size:.2f} {unit}')
print(f'包含: {fc} 文件, {dc} 子文件夹')
"
```


### TXT 文件全能操作 (原生)
用法: python -c "..." [操作] [文件名] [内容]
操作: write (覆盖/新建), read (读取), append (追加), delete (删除)
```
python -c "
import os, sys
if len(sys.argv) < 3: print('❌ 用法: [write|read|append|delete] [文件名] [内容(可选)]'); sys.exit()
op, f = sys.argv[1], sys.argv[2]
content = sys.argv[3] if len(sys.argv) > 3 else ''

try:
    if op == 'write':
        with open(f, 'w', encoding='utf-8') as file: file.write(content)
        print(f'✅ 已新建/覆盖: {f}')
    elif op == 'read':
        if os.path.exists(f): print(f'\n--- {f} ---\n{open(f, encoding=\'utf-8\').read()}')
        else: print('❌ 文件不存在')
    elif op == 'append':
        with open(f, 'a', encoding='utf-8') as file: file.write('\n' + content)
        print(f'✅ 已追加内容到: {f}')
    elif op == 'delete':
        if os.path.exists(f): os.remove(f); print(f'🗑️ 已删除: {f}')
        else: print('❌ 文件不存在')
    else: print(f'❌ 未知操作: {op}')
except Exception as e: print(f'❌ 错误: {e}')
" "write" "demo.txt" "Hello World"

```

### Word 文件操作 (需 python-docx)
用法: python -c "..." [操作] [文件名] [内容]
操作: new (新建), read (读取), add (追加段落)

```
python -c "
import os, sys
try:
    import docx
    if len(sys.argv) < 3: print('❌ 用法: [new|read|add] [文件名] [内容]'); sys.exit()
    op, f = sys.argv[1], sys.argv[2]
    content = sys.argv[3] if len(sys.argv) > 3 else ''

    if op == 'new':
        doc = docx.Document(); doc.add_paragraph(content); doc.save(f)
        print(f'✅ 已创建Word: {f}')
    elif op == 'read':
        if os.path.exists(f): print('\n'.join([p.text for p in docx.Document(f).paragraphs]))
        else: print('❌ 文件不存在')
    elif op == 'add':
        if os.path.exists(f):
            doc = docx.Document(f); doc.add_paragraph(content); doc.save(f)
            print(f'✅ 已追加段落到: {f}')
        else: print('❌ 文件不存在')
except ImportError: print('❌ 需 pip install python-docx')
except Exception as e: print(f'❌ 错误: {e}')
" "new" "demo.docx" "Initial content"
```

### PPT 文件操作 (需 python-pptx)
用法: python -c "..." [操作] [文件名] [标题]
操作: new (新建), read (读取文本), add (加一页)

```
python -c "
import os, sys
try:
    from pptx import Presentation
    if len(sys.argv) < 3: print('❌ 用法: [new|read|add] [文件名] [标题]'); sys.exit()
    op, f = sys.argv[1], sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else 'New Slide'

    if op == 'new':
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        slide.shapes.title.text = title
        prs.save(f)
        print(f'✅ 已创建PPT: {f}')
    elif op == 'read':
        if os.path.exists(f):
            for s in Presentation(f).slides:
                for sh in s.shapes:
                    if hasattr(sh, 'text'): print(sh.text)
        else: print('❌ 文件不存在')
    elif op == 'add':
        if os.path.exists(f):
            prs = Presentation(f)
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            if slide.shapes.title: slide.shapes.title.text = title
            prs.save(f)
            print(f'✅ 已添加页面: {title}')
except ImportError: print('❌ 需 pip install python-pptx')
except Exception as e: print(f'❌ 错误: {e}')
" "new" "demo.pptx" "My Presentation"
```

### PDF 文件操作 (需 PyPDF2)
PDF 文件操作 (参数化)
用法: python -c "..." [操作] [文件名] [其他文件]

```
python -c "
import os, sys
try:
    from PyPDF2 import PdfReader, PdfWriter
    if len(sys.argv) < 3: print('❌ 用法: [read|merge] [文件1] [文件2(仅merge)]'); sys.exit()
    op, f1 = sys.argv[1], sys.argv[2]

    if op == 'read':
        if os.path.exists(f1): print(PdfReader(f1).pages[0].extract_text())
        else: print('❌ 文件不存在')
    elif op == 'merge':
        f2 = sys.argv[3] if len(sys.argv) > 3 else ''
        if os.path.exists(f1) and os.path.exists(f2):
            merger = PdfWriter()
            merger.append(f1); merger.append(f2)
            merger.write('merged.pdf')
            print('✅ 已合并为 merged.pdf')
        else: print('❌ 需要两个有效文件')
except ImportError: print('❌ 需 pip install PyPDF2')
except Exception as e: print(f'❌ 错误: {e}')
" "read" "demo.pdf"
```

### 示例

- 用户说"看看桌面有什么文件" → 列出桌面目录
- 用户说"帮我找一下名字里有 config 的文件" → 搜索文件
- 用户说"项目里有多少个 .py 文件" → 按扩展名搜索
- 用户说"读一下 settings.py 的内容" → 读取文件
- 用户说"这个文件夹多大" → 统计目录大小
- 用户说"增加、删除、修改、查找文件" → 文件操作
### 注意事项




- 所有操作都是只读的，不会创建、修改或删除任何文件
- 搜索时会自动跳过 .git、node_modules、__pycache__ 等目录
- 参数传递: 命令模板中最后的引号部分 ... "操作" "文件名" 是给 AI 替换的参数位置。
- 大文件只显示前 50 行，避免输出过长
- 使用 Python 标准库，无需额外依赖
- 目录路径需要根据实际操作系统调整（Windows 用反斜杠或正斜杠）
- 增加、删除、修改、查找文件操作，输入对应的序号即可
