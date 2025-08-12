# encoding: utf-8
import os
from pathlib import Path

# 客户端工作空间
workspace_path=f"{Path.home()}{os.path.sep}.tool_client"
# 日志保存目录
log_path = f"{workspace_path}{os.path.sep}sys{os.path.sep}log"

# 系统config.yml 中的配置放到这里
sys_params = {}

# {work_id: worker}
webssh_workers = {}


monitor_info = {
    "telnet": None,
    "switch": None,
    "sys_info": None
}