import pytest
import paramiko
import time
from typing import List
from paramiko import SSHClient, AutoAddPolicy

# --------------------------
# 配置项（需根据实际环境修改）
# --------------------------
SSH_HOST = "172.16.104.90"
SSH_PORT = 22
SSH_USERNAME = "root"
SSH_PASSWORD = ""
CYCLE_COUNT = 6  # 测试循环次数
import sys
import os
# 获取当前文件的绝对路径
current_file_path = os.path.abspath(__file__)
# D:\BAKFILE\vs-dr-xiatong\桌面\yipengwu\j6e_sbt\testcases\test_process_restart.py
# 定位到项目根目录（j6e_sbt）
project_root = os.path.dirname(os.path.dirname(current_file_path))
# 将项目根目录添加到模块搜索路径
sys.path.insert(0, project_root)
# 导入目标文件夹中的模块
from interface.ssh_script import *
# --------------------------
# 进程配置数据（根据提供的信息定义）
# --------------------------
PROCESS_NAMES = [
"phm_gflags.conf",
"diagnostic-server",
"pki_mgr",
"phimonitor_gflags_master.conf",
"sensor_center_gflags_camera.conf",
"file_installer",
"diagnostic-control",
"sensor_center_gflags_radar.conf",
"outpost_gflags.conf",
"perception_gflags_vio_j6e.conf",
"param_manager_gflags.conf",
"parking_static_fusion.dag",
"odcd_log.json",
"safe_function_gflags.conf",
"fusion.dag -f config/fusion.conf -l config/fusion_log_conf.json",
"maploc_gflags.conf",
"calibration_gflag.conf",
"parking_pnc_log.json",
"pp_node_log_conf.json",
"control_gflags.conf",
"sr_log_conf.json",
"hmi_proxy_log.json",
"fsfusion.conf -l ./config/fsfusion_log_conf.json",
]


SCRIPT_PATHS = [
"/app/phigent/psd-release/phm-daemon/launch",
"/app/phigent/psd-release/diagnostic_server/launch",
"/app/phigent/psd-release/pki_mgr/launch",
"/app/phigent/psd-release/phimonitor/launch",
"/app/phigent/psd-release/sensor_center_cam/launch",
"/app/phigent/psd-release/file_installer/launch",
"/app/phigent/psd-release/diagnostic_control/launch",
"/app/phigent/psd-release/sensor_center_radar/launch",
"/app/phigent/psd-release/outpost/launch",
"/app/phigent/psd-release/perception/launch",
"/app/phigent/psd-release/parameter_manager/launch",
"/app/phigent/psd-release/parking_static_fusion/launch",
"/app/phigent/psd-release/odc_detection/launch",
"/app/phigent/psd-release/safefunc/launch",
"/app/phigent/psd-release/fusion/launch",
"/app/phigent/psd-release/maploc/launch",
"/app/phigent/psd-release/calibration_app/launch",
"/app/phigent/psd-release/parking_planning_pnc/launch",
"/app/phigent/psd-release/pp_node/launch",
"/app/phigent/psd-release/control/launch",
"/app/phigent/psd-release/scene_recovery/launch",
"/app/phigent/psd-release/hmi_proxy/launch",
"/app/phigent/psd-release/parking_freespace_fusion/launch",
]

SCRIPT_FILES = [
"launch_phm_daemon.sh",
"launch_diag-server.sh",
"launch_pki_mgr.sh",
"launch_phimonitor_master.sh",
"launch_camera.sh",
"launch_file_installer.sh",
"launch_diag-control.sh",
"launch_radar.sh",
"launch_outpost.sh",
"launch_perception.sh -> launch_perception_vio_j6e.sh",
"launch_param_manager.sh",
"launch_parking_static_fusion.sh",
"launch_odc_detection.sh",
"launch_safe_function.sh",
"launch_fusion.sh",
"launch_maploc.sh",
"launch_calibapp.sh",
"launch_parking_pnc.sh",
"launch_pp_node.shlaunch_control.sh",
"launch_control.sh",
"launch_scene_recovery.sh",
"launch_hmi_proxy.sh",
"launch_parking_freespace_fusion.sh",
]

# --------------------------
# Fixtures
# --------------------------
@pytest.fixture(scope="session")

def ssh_client() -> SSHClient:
    """返回 SSHClient 实例（确保返回对象类型正确）"""
    client = SSHClient()
    client.set_missing_host_key_policy(AutoAddPolicy())
    logger.info("Connecting...")  # 添加调试信息
    try:
        client.connect(SSH_HOST, port=SSH_PORT, 
                     username=SSH_USERNAME, password=SSH_PASSWORD,timeout=10)
        logger.info("Connected连接成功")  # 确认连接成功
        yield client  # 测试期间保持连接
    except Exception as e:
        logger.info(f"SSH连接失败: {str(e)}")
    finally:
        client.close()   #测试结束后自动关闭



# --------------------------
# 工具函数
# --------------------------
def execute_ssh_command(client, command: str) -> str:
    """执行SSH命令并返回输出结果"""
    stdin, stdout, stderr = client.exec_command(command)
    return stdout.read().decode().strip()


def get_process_pids(client, process_name: str) -> List[str]:
    """获取指定进程的PID列表"""
    # 使用pgrep更可靠地获取PID
    command =f"ps -ef | grep -v grep | grep '{process_name}' | awk '{{print $2}}'"
    output = execute_ssh_command(client, command)
    return output.splitlines() if output else []

def kill_process(client, process_name: str):
    """强制终止进程"""
    execute_ssh_command(client, f"pkill -f -9 '{process_name}'")

def start_process(client, script_path: str, script_file: str):
    """启动指定进程"""
    # 处理符号链接文件
    clean_script = script_file.split("->")[0].strip()
    command = f"cd {script_path} && nohup bash {clean_script} > /dev/null 2>&1 &"
    
    execute_ssh_command(client, command)

# --------------------------
# 主测试逻辑
# --------------------------
def test_Autorestart(ssh_client: SSHClient):
    # failures = []
    logger.info(type(ssh_client))  # 应该是paramiko.SSHClient实例
    flag = True

    for cycle in range(1, CYCLE_COUNT + 1):
        logger.info(f'---------------开始测试循环 {cycle}')
        for idx in range(len(PROCESS_NAMES)):
            process_name = PROCESS_NAMES[idx]
            script_path = SCRIPT_PATHS[idx]
            script_file = SCRIPT_FILES[idx]

            try:
            # 步骤1: 获取旧PID
                old_pids = get_process_pids(ssh_client, process_name)
                logger.info(f"循环第{cycle}次，进程{process_name}的旧PID为{old_pids}")
            # 步骤2: 终止进程   
                if old_pids:
                    kill_process(ssh_client, process_name)
            # 步骤3:等待4s
                    time.sleep(8)
            # 步骤4：检查检查是否自动拉起和进程新PID
                    new_pids = get_process_pids(ssh_client,process_name)

                    if new_pids:
            #步骤5：检查新的pid是否变化
                        if set(new_pids)!=set(old_pids):    
                            logger.info(f"[测试通过]第{cycle}次，手动kill 进程{process_name}已被EM进程自动拉起 | 新PID: {new_pids}")
                            continue
                        else:
                            logger.info(f"第{cycle}次，进程{process_name} PID {old_pids}号未发生变化，无法手动杀掉")
                    else:
                        logger.info(f"第{cycle}次进程{process_name}被杀死，不会被EM进程自动拉起。")
                        if cycle == 4:
                            logger.info(f"[测试通过]")
                        else:
                            logger.error(f"[测试NG]第{cycle}次进程{process_name}杀死后不会被EM自拉起")
                            flag = False
                          
            # #步骤6：cd到脚本目录，手动拉起进程脚本        
            #             start_process(ssh_client, script_path, script_file)
                      
            #             time.sleep(4)
            # #步骤7：再次检查，手动是否能拉起进程
            #             restarted_pids = get_process_pids(ssh_client,process_name)
            #             if not restarted_pids:
            #                 logger.error(f"[测试失败]循环第{cycle}次，进程{process_name} 手动拉起失败。") 
            #             else:
            #                 logger.error(f"[测试通过]循环第{cycle}次，进程{process_name} 手动拉起成功。PID号 {restarted_pids}")                       
            #     else:
            #         logger.error(f"[测试失败]循环第{cycle}次未找到 {process_name} 进程,进程不存在。") 
            except Exception as e:
                logger.error(f"[测试异常]循环第{cycle}次 | 进程{process_name} | 异常: {str(e)}")    
                flag = False          
        continue




# def test_Autorestart(ssh_client: SSHClient):
#     for cycle in range(1, CYCLE_COUNT + 1):
#         logger.info(f'---------------开始测试循环 {cycle}')
#         for idx in range(len(PROCESS_NAMES)):
#             process_name = PROCESS_NAMES[idx]
#             script_path = SCRIPT_PATHS[idx]
#             script_file = SCRIPT_FILES[idx]




# @pytest.mark.parametrize("process_name, expected", [
#     (ssh_client, True),
#     (test_process_restart, True)
# ])


# def test_processrestart(process_name, expected):
#     print()
#     assert process_name() == expected