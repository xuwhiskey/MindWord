---
name: 邮件发送
emoji: "\U0001F4E7"
description: 通过 SMTP 发送邮件，支持 QQ、163、Gmail 等邮箱
requires:
  - python3
---

使用 Python smtplib 发送邮件。需要用户提供 SMTP 配置或使用环境变量。

### 命令格式

生成一条 `python -c '...'` 命令，使用 SMTP 发送邮件。

### 常用邮箱 SMTP 配置

| 邮箱 | SMTP 地址 | 端口 | 说明 |
|------|-----------|------|------|
| QQ 邮箱 | smtp.qq.com | 465 (SSL) | 需要开启 SMTP 并获取授权码 |
| 163 邮箱 | smtp.163.com | 465 (SSL) | 需要开启 SMTP 并设置授权码 |
| Gmail | smtp.gmail.com | 587 (TLS) | 需要应用专用密码 |
| Outlook | smtp.office365.com | 587 (TLS) | 使用账号密码 |

### 发送邮件（QQ 邮箱）

```
python -c "
import smtplib,os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

smtp_host='smtp.qq.com'
smtp_port=465
sender=os.environ.get('EMAIL_USER','你的邮箱@qq.com')
password=os.environ.get('EMAIL_PASS','你的授权码')
receiver='收件人邮箱'
subject='邮件主题'
body='邮件正文内容'

msg=MIMEMultipart()
msg['From']=sender
msg['To']=receiver
msg['Subject']=subject
msg.attach(MIMEText(body,'plain','utf-8'))

try:
    server=smtplib.SMTP_SSL(smtp_host,smtp_port,timeout=10)
    server.login(sender,password)
    server.sendmail(sender,receiver,msg.as_string())
    server.quit()
    print(f'✅ 邮件已发送至 {receiver}')
except Exception as e:
    print(f'❌ 发送失败: {e}')
"
```

### 发送邮件（163 邮箱）

```
python -c "
import smtplib,os
from email.mime.text import MIMEText
sender=os.environ.get('EMAIL_USER','你的邮箱@163.com')
password=os.environ.get('EMAIL_PASS','你的授权码')
receiver='收件人邮箱'
msg=MIMEText('邮件正文','plain','utf-8')
msg['From']=sender
msg['To']=receiver
msg['Subject']='邮件主题'
try:
    server=smtplib.SMTP_SSL('smtp.163.com',465,timeout=10)
    server.login(sender,password)
    server.sendmail(sender,receiver,msg.as_string())
    server.quit()
    print(f'✅ 邮件已发送至 {receiver}')
except Exception as e:
    print(f'❌ 发送失败: {e}')
"
```

### 示例

- 用户说"发一封邮件给 xxx@qq.com" → 使用 QQ 邮箱 SMTP 发送
- 用户说"用 163 邮箱发邮件给同事" → 使用 163 邮箱 SMTP 发送
- 用户说"给 xxx 发邮件，标题是会议通知，内容是明天上午10点开会" → 填入相应字段

### 注意事项

- 发送前需确认收件人地址和邮件内容，避免误发
- 邮箱密码/授权码建议通过环境变量 EMAIL_USER 和 EMAIL_PASS 配置，不要硬编码
- QQ 邮箱需要在设置中开启 SMTP 服务并生成授权码
- 163 邮箱需要在设置中开启 POP3/SMTP 服务并设置客户端授权码
- 使用 Python 标准库 smtplib，无需额外依赖
