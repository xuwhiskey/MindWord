---
name: Shell终端
emoji: "\U0001F4BB"
description: Execute shell/bash commands for system operations, file browsing, process management, and general terminal tasks. 执行Shell命令，支持文件浏览、进程管理、系统操作等终端任务。
requires: []
---

## Shell终端

### 概述
通用 Shell 终端技能，可执行各类 Bash/Shell 命令。适用于文件浏览、目录操作、文本处理、进程查看、网络诊断等场景。

### 使用场景
- 用户: "列出当前目录的文件" -> 执行 ls -la
- 用户: "查看磁盘使用情况" -> 执行 df -h
- 用户: "查看当前目录" -> 执行 pwd
- 用户: "显示系统时间" -> 执行 date
- 用户: "查看正在运行的进程" -> 执行 ps aux 或 tasklist (Windows)
- 用户: "查找名为config的文件" -> 执行 find / -name "config*" -type f 2>/dev/null | head -20
- 用户: "查看文件内容" -> 执行 cat filename
- 用户: "查看环境变量" -> 执行 env 或 printenv
- 用户: "ping一下百度" -> 执行 ping -c 4 baidu.com
- 用户: "查看端口占用" -> 执行 netstat -tlnp 或 ss -tlnp
- 用户: "统计文件行数" -> 执行 wc -l filename
- 用户: "创建一个目录test" -> 执行 mkdir -p test
- 用户: "查看内存使用" -> 执行 free -h 或 python -c "import psutil; print(psutil.virtual_memory())"

### 执行指南

#### 命令生成规则
1. 根据用户的自然语言描述，生成对应的 Shell 命令
2. 优先使用标准 Unix/Linux 命令（ls, cat, grep, find, ps, df, du, netstat 等）
3. 如果在 Windows 环境下，使用 Git Bash 兼容的命令或 Python 替代方案
4. 对于复杂任务，可以使用管道（|）组合多个命令
5. 对于需要格式化输出的场景，可以配合 awk、sed、sort 等工具

#### 常用命令参考

**文件与目录操作:**
```
ls -la                          # 列出所有文件（含隐藏文件）
ls -lah --sort=size             # 按大小排序
pwd                             # 当前工作目录
tree -L 2                       # 目录树（2层深度）
find . -name "*.py" -type f     # 查找Python文件
du -sh *                        # 各子目录/文件大小
cat filename                    # 查看文件内容
head -n 20 filename             # 查看前20行
tail -n 20 filename             # 查看后20行
wc -l filename                  # 统计行数
mkdir -p path/to/dir            # 创建多级目录
cp -r source dest               # 复制目录
mv old new                      # 移动/重命名
```

**文本搜索与处理:**
```
grep -rn "pattern" .            # 递归搜索文本
grep -i "pattern" file          # 不区分大小写搜索
sed 's/old/new/g' file          # 文本替换（显示结果，不修改文件）
awk '{print $1, $3}' file       # 提取列
sort file | uniq -c | sort -rn  # 统计并排序
```

**系统信息:**
```
uname -a                        # 系统信息
date                            # 当前时间
uptime                          # 运行时间
whoami                          # 当前用户
df -h                           # 磁盘空间
free -h                         # 内存使用（Linux）
ps aux | head -20               # 进程列表
top -bn1 | head -20             # 系统负载（Linux）
```

**网络诊断:**
```
ping -c 4 hostname              # 网络连通性
curl -s -o /dev/null -w "%{http_code}" URL  # HTTP状态码
netstat -tlnp                   # 监听端口（Linux）
ss -tlnp                        # 监听端口（Linux新版）
ip addr                         # 网络接口
nslookup domain                 # DNS查询
```

**Python 替代方案（跨平台兼容）:**
```
python -c "import os; print(os.getcwd())"                    # 当前目录
python -c "import os; [print(f) for f in os.listdir('.')]"    # 列出文件
python -c "import platform; print(platform.uname())"         # 系统信息
python -c "import shutil; u=shutil.disk_usage('/'); print(f'总计:{u.total//2**30}GB 已用:{u.used//2**30}GB 可用:{u.free//2**30}GB')"  # 磁盘
```

### 注意事项
- 禁止执行破坏性命令（rm -rf /、mkfs、format、shutdown 等）
- 禁止执行涉及提权的命令（sudo、su 等），除非明确授权
- 长时间运行的命令（如 watch、tail -f）需要添加超时限制
- 涉及大量输出的命令应配合 head 或 tail 限制输出行数
- 在 Windows 环境下优先使用 Python 替代方案确保兼容性
