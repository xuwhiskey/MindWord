---
name: 系统健康检查
emoji: "\U0001F6E1\uFE0F"
description: 检查系统安全状态、端口占用、磁盘空间、内存使用等健康指标
requires:
  - python3
---

使用 Python 对本机进行健康检查和安全诊断。

### 命令格式

生成一条 `python -c '...'` 命令，执行系统健康检查。

### 综合健康报告

```
python -c "
import os,platform,shutil,socket,datetime
print('='*50)
print('系统健康检查报告')
print(f'检查时间: {datetime.datetime.now().strftime(\"%Y-%m-%d %H:%M:%S\")}')
print('='*50)

# 1. 系统信息
u=platform.uname()
print(f'\n【系统信息】')
print(f'  操作系统: {u.system} {u.release}')
print(f'  主机名: {u.node}')
print(f'  架构: {u.machine}')
print(f'  Python: {platform.python_version()}')

# 2. 磁盘检查
print(f'\n【磁盘空间】')
if os.name=='nt':
    for d in ['C:','D:','E:']:
        try:
            t,used,f=shutil.disk_usage(d+'\\\\')
            pct=used/t*100
            status='⚠️ 警告' if pct>85 else '✅ 正常'
            print(f'  {d} {used//(1024**3)}GB/{t//(1024**3)}GB ({pct:.1f}%) {status}')
        except: pass
else:
    t,used,f=shutil.disk_usage('/')
    pct=used/t*100
    status='⚠️ 警告' if pct>85 else '✅ 正常'
    print(f'  / {used//(1024**3)}GB/{t//(1024**3)}GB ({pct:.1f}%) {status}')

# 3. 内存检查 (Windows)
if os.name=='nt':
    import ctypes
    class MS(ctypes.Structure):
        _fields_=[('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
    m=MS(); m.dwLength=ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    status='⚠️ 警告' if m.dwMemoryLoad>85 else '✅ 正常'
    print(f'\n【内存使用】')
    print(f'  使用率: {m.dwMemoryLoad}% {status}')
    print(f'  总内存: {m.ullTotalPhys//(1024**3)}GB')
    print(f'  可用: {m.ullAvailPhys//(1024**3)}GB')

# 4. CPU 核心数
print(f'\n【CPU】')
print(f'  核心数: {os.cpu_count()}')

# 5. 网络连通性
print(f'\n【网络检查】')
for host,name in [('8.8.8.8','Google DNS'),('114.114.114.114','114 DNS'),('223.5.5.5','阿里 DNS')]:
    try:
        s=socket.create_connection((host,53),timeout=3); s.close()
        print(f'  {name} ({host}): ✅ 可达')
    except:
        print(f'  {name} ({host}): ❌ 不可达')

print(f'\n{'='*50}')
print('检查完成')
"
```

### 端口占用检查

```
python -c "
import socket
common_ports={'80':'HTTP','443':'HTTPS','22':'SSH','3306':'MySQL','5432':'PostgreSQL','6379':'Redis','8080':'HTTP-Alt','8000':'Dev Server','3000':'Node','5173':'Vite'}
print('常用端口检查:\n')
for port_str,name in common_ports.items():
    port=int(port_str)
    s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    s.settimeout(1)
    result=s.connect_ex(('127.0.0.1',port))
    status='🔴 占用' if result==0 else '🟢 空闲'
    print(f'  端口 {port:>5} ({name:>12}): {status}')
    s.close()
"
```

### 示例

- 用户问"检查一下系统状态" → 运行综合健康报告
- 用户问"磁盘还有多少空间" → 综合报告中的磁盘部分
- 用户问"看看哪些端口被占用了" → 端口占用检查
- 用户问"网络通不通" → 综合报告中的网络检查

### 注意事项

- 所有检查均为只读操作，不会修改任何系统配置
- Windows 和 Linux 都支持，代码中已做平台兼容
- 磁盘使用超过 85% 会标记为警告
- 内存使用超过 85% 会标记为警告
- 网络检查通过尝试连接 DNS 服务的 53 端口实现
