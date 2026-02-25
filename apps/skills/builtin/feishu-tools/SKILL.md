---
name: 飞书工具
emoji: "\U0001F4E8"
description: 通过 Python 调用飞书 Open API 发送消息、查询群成员、查询日程等
requires:
  - python3
---

使用 Python 调用飞书 Open API。凭证从本地配置文件 `config/feishu_config.json` 自动读取。

### 命令格式

生成一条 `python -c '...'` 命令完成飞书 API 调用。

### 关键规则（必须遵守）

1. **URL 中绝对禁止出现中文或非 ASCII 字符**。如果 URL 的 query 参数包含中文，必须用 `urllib.parse.quote(text)` 编码
2. 中文内容只能出现在 POST 请求的 JSON body 中（通过 `json.dumps` 自动处理编码）
3. 每个命令都必须导入 `urllib.request,urllib.parse,urllib.error,json,os`
4. **所有 urlopen 调用都必须用 try/except 包裹**，捕获 `urllib.error.HTTPError` 并打印 `e.read().decode()` 获取飞书返回的错误详情
5. 不要用 f-string 把可能含中文的变量拼接到 URL 中

### 通用代码模板（每个命令必须包含）

配置文件 `config/feishu_config.json` 由系统自动维护，包含：
- `app_id` / `app_secret` — 飞书应用凭证
- `chat_ids` — 工作流中配置的群聊 ID 列表（可直接使用，无需用户手动输入）
- `application_id` — 关联的应用 ID

```python
import urllib.request,urllib.parse,urllib.error,json,os

config_path=os.path.join(os.path.dirname(os.path.abspath('main.py')),'config','feishu_config.json')
with open(config_path,'r',encoding='utf-8') as f:
    cfg=json.load(f)
app=cfg['apps'][0]

# 可用的群聊 ID 列表（工作流中配置的发送目标）
chat_ids=app.get('chat_ids',[])

def feishu_api(url,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=json.dumps(data).encode('utf-8') if data else None
    req=urllib.request.Request(url,data=body,headers=headers)
    try:
        resp=urllib.request.urlopen(req,timeout=15)
        return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err_body=e.read().decode('utf-8','replace')
        print('HTTP Error',e.code,e.reason)
        print('Response:',err_body)
        return json.loads(err_body) if err_body.startswith('{') else {'code':-1,'msg':err_body}

# 获取 token
r=feishu_api('https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
    data={'app_id':app['app_id'],'app_secret':app['app_secret']})
token=r.get('tenant_access_token','')
if not token:
    print('ERROR: get token failed, response:',r)
    exit(1)
```

### 发送消息

发送消息时，优先使用配置中的 `chat_ids[0]` 作为目标。`receive_id` 和消息文本通过 JSON body 传递，中文安全。

```
python -c "
import urllib.request,urllib.parse,urllib.error,json,os
config_path=os.path.join(os.path.dirname(os.path.abspath('main.py')),'config','feishu_config.json')
with open(config_path,'r',encoding='utf-8') as f:
    cfg=json.load(f)
app=cfg['apps'][0]
chat_ids=app.get('chat_ids',[])
def feishu_api(url,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=json.dumps(data).encode('utf-8') if data else None
    req=urllib.request.Request(url,data=body,headers=headers)
    try:
        return json.loads(urllib.request.urlopen(req,timeout=15).read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err=e.read().decode('utf-8','replace')
        print('HTTP Error',e.code,err)
        return {'code':-1,'msg':err}
r=feishu_api('https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',data={'app_id':app['app_id'],'app_secret':app['app_secret']})
token=r.get('tenant_access_token','')
if not token:
    print('ERROR: get token failed:',r)
    exit(1)
receive_id=chat_ids[0] if chat_ids else 'TARGET_CHAT_ID'
msg_text='MESSAGE_CONTENT'
r2=feishu_api('https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id',
    data={'receive_id':receive_id,'msg_type':'text','content':json.dumps({'text':msg_text})},token=token)
print('result:',r2.get('code','-1'),r2.get('msg',''))
"
```

### 查询群列表

```
python -c "
import urllib.request,urllib.parse,urllib.error,json,os
config_path=os.path.join(os.path.dirname(os.path.abspath('main.py')),'config','feishu_config.json')
with open(config_path,'r',encoding='utf-8') as f:
    cfg=json.load(f)
app=cfg['apps'][0]
def feishu_api(url,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=json.dumps(data).encode('utf-8') if data else None
    req=urllib.request.Request(url,data=body,headers=headers)
    try:
        return json.loads(urllib.request.urlopen(req,timeout=15).read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err=e.read().decode('utf-8','replace')
        print('HTTP Error',e.code,err)
        return {'code':-1,'msg':err}
r=feishu_api('https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',data={'app_id':app['app_id'],'app_secret':app['app_secret']})
token=r.get('tenant_access_token','')
if not token:
    print('ERROR: get token failed:',r)
    exit(1)
d=feishu_api('https://open.feishu.cn/open-apis/im/v1/chats?page_size=20',token=token)
chats=d.get('data',{}).get('items',[])
print('total:',len(chats))
for c in chats:
    print('  name:',c.get('name',''),'chat_id:',c.get('chat_id',''))
"
```

### 查询群成员列表

优先使用配置中的 `chat_ids[0]`，如果用户指定了群名则先查群列表获取对应 chat_id。

```
python -c "
import urllib.request,urllib.parse,urllib.error,json,os
config_path=os.path.join(os.path.dirname(os.path.abspath('main.py')),'config','feishu_config.json')
with open(config_path,'r',encoding='utf-8') as f:
    cfg=json.load(f)
app=cfg['apps'][0]
chat_ids=app.get('chat_ids',[])
def feishu_api(url,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=json.dumps(data).encode('utf-8') if data else None
    req=urllib.request.Request(url,data=body,headers=headers)
    try:
        return json.loads(urllib.request.urlopen(req,timeout=15).read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err=e.read().decode('utf-8','replace')
        print('HTTP Error',e.code,err)
        return {'code':-1,'msg':err}
r=feishu_api('https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',data={'app_id':app['app_id'],'app_secret':app['app_secret']})
token=r.get('tenant_access_token','')
if not token:
    print('ERROR: get token failed:',r)
    exit(1)
chat_id=chat_ids[0] if chat_ids else 'TARGET_CHAT_ID'
url='https://open.feishu.cn/open-apis/im/v1/chats/'+urllib.parse.quote(chat_id,safe='')+'/members?page_size=50'
d=feishu_api(url,token=token)
items=d.get('data',{}).get('items',[])
total=d.get('data',{}).get('member_total',len(items))
print('total:',total)
for m in items:
    print('  name:',m.get('name',''),'id:',m.get('member_id',''))
"
```

### 查询日历列表

```
python -c "
import urllib.request,urllib.parse,urllib.error,json,os
config_path=os.path.join(os.path.dirname(os.path.abspath('main.py')),'config','feishu_config.json')
with open(config_path,'r',encoding='utf-8') as f:
    cfg=json.load(f)
app=cfg['apps'][0]
def feishu_api(url,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=json.dumps(data).encode('utf-8') if data else None
    req=urllib.request.Request(url,data=body,headers=headers)
    try:
        return json.loads(urllib.request.urlopen(req,timeout=15).read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err=e.read().decode('utf-8','replace')
        print('HTTP Error',e.code,err)
        return {'code':-1,'msg':err}
r=feishu_api('https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',data={'app_id':app['app_id'],'app_secret':app['app_secret']})
token=r.get('tenant_access_token','')
if not token:
    print('ERROR: get token failed:',r)
    exit(1)
d=feishu_api('https://open.feishu.cn/open-apis/calendar/v4/calendars',token=token)
for c in d.get('data',{}).get('calendar_list',[]):
    print('calendar:',c.get('summary',''),'id:',c.get('calendar_id',''))
"
```

### 查询用户信息

```
python -c "
import urllib.request,urllib.parse,urllib.error,json,os
config_path=os.path.join(os.path.dirname(os.path.abspath('main.py')),'config','feishu_config.json')
with open(config_path,'r',encoding='utf-8') as f:
    cfg=json.load(f)
app=cfg['apps'][0]
def feishu_api(url,data=None,token=None):
    headers={'Content-Type':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=json.dumps(data).encode('utf-8') if data else None
    req=urllib.request.Request(url,data=body,headers=headers)
    try:
        return json.loads(urllib.request.urlopen(req,timeout=15).read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err=e.read().decode('utf-8','replace')
        print('HTTP Error',e.code,err)
        return {'code':-1,'msg':err}
r=feishu_api('https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',data={'app_id':app['app_id'],'app_secret':app['app_secret']})
token=r.get('tenant_access_token','')
if not token:
    print('ERROR: get token failed:',r)
    exit(1)
d=feishu_api('https://open.feishu.cn/open-apis/contact/v3/users?page_size=10',token=token)
for u in d.get('data',{}).get('items',[]):
    print('user:',u.get('name',''),'id:',u.get('user_id',''))
"
```

### 在 URL 中使用变量的安全写法

```python
# 正确 - 路径参数使用 quote 编码
url = 'https://open.feishu.cn/open-apis/im/v1/chats/' + urllib.parse.quote(chat_id, safe='') + '/members'

# 正确 - query 参数使用 urlencode
params = urllib.parse.urlencode({'page_size': '20', 'query': search_text})
url = 'https://open.feishu.cn/open-apis/xxx?' + params

# 错误 - f-string 直接拼接（变量含中文会崩溃）
# url = f'https://open.feishu.cn/open-apis/im/v1/chats/{chat_id}/members'
```

### 示例

- 用户说"给群里发个消息" → 先查群列表获取 chat_id，再发送消息
- 用户问"我有哪些日历" → 查询日历列表
- 用户问"看看飞书上有哪些人" → 查询用户信息
- 用户问"飞书群里有多少人" → 查询群成员列表
- 用户问"列出所有群聊" → 查询群列表

### 注意事项

- 凭证从 `config/feishu_config.json` 自动读取，**工作流保存时自动从飞书节点同步**
- 配置文件格式: `{"apps": [{"app_id": "...", "app_secret": "...", "chat_ids": ["oc_xxx"]}]}`
- `chat_ids` 列表来自工作流中飞书发送节点配置的目标 ID，发消息或查群成员时应优先使用
- 不同 API 需要不同的应用权限，请在飞书开放平台配置相应权限
- 所有 API 响应为 JSON 格式
- **URL 必须纯 ASCII**，中文内容只能放在 POST body 的 JSON 里或用 `urllib.parse.quote()` 编码
- **所有 HTTP 请求必须有 try/except 错误处理**，捕获 HTTPError 并打印响应体
- 如果 `chat_ids` 为空，需要先调用查询群列表 API 获取可用的 chat_id
