
import pytest 
import sys
import os
import re
import test_car_wake_up
import time
import re
from collections import defaultdict
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.uds import *
from tools.can_zlg.zlgcan import *
from interface.power_control import*
from interface.serialLog_control import SerialLogger
current_file_path = os.path.abspath(__file__)
project_root = os.path.dirname(os.path.dirname(current_file_path))
sys.path.insert(0, project_root)
from enum import Enum
from typing import List, Dict,Tuple

ip = "ADCU_B_1000_T4"
serial_com = args['serial_com_mcu']
CYCLE_COUNT = 4  # 测试循环次数
zcanlib = ZCAN()
port = 'COM7'

def synctime():
    SshShell(ip, ['pkill -15 -f ptp4l','pkill -15 -f phc2sys'])
    modify_datetime(ip)


# 定义模式枚举
class SystemMode(Enum):
    PreSleep = "PreSleep"
    Normal = "Normal"
    Sentry = "Sentry"
    Upgrading = "Upgrading"
    Calibration = "Calibration"
    DataReturn = "DataReturn"
    Error = "Error"

# 定义各模式对应的预期进程
MODE_PROCESS_MAP: Dict[SystemMode, List[str]] = {
    SystemMode.PreSleep: [""],
    SystemMode.Normal: ["phm_gflags.conf",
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
                        "vwr",
                        "calibration_gflag.conf",
                        "parking_pnc_log.json",
                        "pp_node_log_conf.json",
                        "control_gflags.conf",
                        "sr_log_conf.json",
                        "hmi_proxy_log.json",
                        "fsfusion.dag",],

    SystemMode.Sentry: ["phm_gflags.conf",
                        "phimonitor_gflags_master.conf",
                        "diagnostic-server",
                        "param_manager_gflags.conf",
                        "pki_mgr",
                        "outpost_gflags.conf",
                        "adcu_update_agent",
                        "file_installer",
                        ],


    SystemMode.Upgrading: ["phm_gflags.conf",
                           "phimonitor_gflags_master.conf",
                           "diagnostic-server",
                           "param_manager_gflags.conf",
                           "pki_mgr",
                           "file_installer",
                           "diagnostic-control",
                        ],

    SystemMode.Calibration: ["phm_gflags.conf",
                             "phimonitor_gflags_master.conf",
                             "diagnostic-server",
                             "param_manager_gflags.conf",
                             "pki_mgr",
                             "calibration_gflag.conf",
                             "perception_gflags_vio_j6e.conf",
                             "vwr",
                             "sensor_center_gflags_camera.conf",
                             "sr_log_conf.json",
                             "hmi_adapter",
                             ],

    SystemMode.DataReturn: ["phm_gflags.conf",
                             "phimonitor_gflags_master.conf",
                             "diagnostic-server",
                             "param_manager_gflags.conf",
                             "pki_mgr",
                             "file_installer",
                             "outpost_gflags.conf",
                             "adcu_update_agent",
                             "hmi_adapter",
                             "sensor_center_gflags_camera.conf",
                             "sensor_center_rtk",
                            ],

    SystemMode.Error: [""]
}

# 修改进程检查逻辑---------------------------------------------
def check_processes(ip: str, expected: List[str]) -> Tuple[bool, List[str]]:
    """增强版进程检查（显式逻辑分支版本）
    Args:
        ip: 目标设备IP
        expected: 预期存在的进程关键词列表   
    Returns:
        Tuple[是否检查通过, 缺失进程列表]
    """
    missing = []
    try:
        ps_output = ExecCommand(ip,"ps aux",True)
        if not ps_output:
            logger.error("获取进程列表失败: 返回空值")
            return (False, ["获取进程列表失败"])
        
        running_processes = []
        # 显式遍历处理每一行
        for line in ps_output.split('\n'):
            stripped_line = line.strip()
            if stripped_line:  # 跳过空行
                running_processes.append(stripped_line)
        
        logger.debug(f"当前运行进程数: {len(running_processes)}")
        for expected_cmd in expected:
            found = False  # 标记是否找到当前进程
            # 显式遍历检查每个运行中的进程
            for cmd in running_processes:
                if expected_cmd in cmd:
                    found = True
                    logger.debug(f"✅ 找到匹配进程: {expected_cmd} -> {cmd[:50]}...")  # 截断长日志
                    break  # 找到后立即跳出循环

            # 根据检查结果处理
            if not found:
                logger.error(f"❌ 未找到预期进程: {expected_cmd}")
                missing.append(expected_cmd)

                        # 最终结果判断
        if not missing:
            logger.info("✅ 所有预期进程检查 Passed")
            return (True, [])
        else:
            logger.error(f"缺失 {len(missing)} 个进程: {missing}")
            return (False, missing)
            
    except Exception as e:
        logger.exception("进程检查发生异常")
        return (False, [f"检查异常: {str(e)}"])

#em-config etc配置进程名称
emconfig_PROCESS_NAMES = [
"adcu_update_agent",
"calibration_app",
"control",
"diagnostic_control",
"diagnostic_server",
"file_installer",
"fusion",
"hmi_adapter",
"odcd",
"pg_outpost_node",
"param_manager",
"fsfusion",
"parking_planning",
"pg_perception_node",
"pg_phimonitor",
"phm-daemon",
"pki_mgr",
"prediction",
"safe_function",
"scenerecovery",
"sensor_center_gflags_camera ",
"sensor_center_radar",
"sensor_center_rtk",
"vwr",
]

platform_process = ["diagnostic_server","phm-daemon","parameter_manager","phimonitor","pki_mgr"]

UserfunctionGroup_process = ["adcu_update_agent",
"calibration_app",
"control",
"diagnostic_control",
"file_installer",
"fusion",
"hmi_proxy",
"odcd",
"outpost",
"fsfusion",
"parking_planning",
"perception",
"pp_node",
"prediction",
"safe_function_gflags",
"scenerecovery",
"sensor_center_cam",
"sensor_center_radar",
"sensor_center_rtk",
"vwr_map_node"]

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
# "maploc_gflags.conf",
"calibration_gflag.conf",
"parking_pnc_log.json",
"pp_node_log_conf.json",
"control_gflags.conf",
"sr_log_conf.json",
"hmi_proxy_log.json",
"fsfusion.conf -l ./config/fsfusion_log_conf.json",
]

# 获取系统当前模式---------------------------------------------
def get_current_systemmode():
    MM_SYSTEMmode = {
        1:"PreSleep",
        3:"Normal",
        4:"Sentry",
        5:"Upgrading",
        6:"Calibration",
        7:"dataReturn",
        8:"Error",}
    command = "grep 'ModeMgr_Current_Mode' /log/mcu/message | tail -n 1"
    try:
        current_mode=ExecCommand(ip,command,True)
        if not current_mode:
            return None
        match = re.search(r'ModeMgr_Current_Mode:\s*(\d+)', current_mode.strip())
        if match:
            mode_code = int(match.group(1))
            return MM_SYSTEMmode.get(mode_code, f"Unknown Mode {mode_code}")
        else:
            return "No valid mode found"
    except Exception as e:
        return f"Error: {str(e)}"

def get_process_pids(ip,process_name: str) -> List[str]:
    """获取指定进程的PID列表"""
    # 使用pgrep更可靠地获取PID
    command =f"ps -ef | grep -v grep | grep '{process_name}' | awk '{{print $2}}'"
    output = ExecCommand(ip, command,True)
    return output.splitlines() if output else []

def kill_process(ip,process_name: str):
    """强制终止进程"""
    ExecCommand(ip, f"pkill -f -9 '{process_name}'")

def case_EM_001_MachineFG_test():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*1.log | grep 'Activating MachineFG.Startup'", True)
    if info1:
        logger.info(f'✅--case_EM_001-KL15 on,MachineFG切换到Startup状态')
        flag = True
    else:
        logger.error('❌---case_EM_001-KL15 on,MachineFG未执行切换Startup指令')
        flag = False
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(20) 
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*2.log | grep 'Activating MachineFG.Off'", True)
    if info2:
        logger.info(f'✅---case_EM_001-KL15 off,MachineFG切换到off状态')
        flag = True
    else:
        logger.error('❌---case_EM_001-KL15 off,MachineFG未执行切换off指令')
        flag = False
    return flag

def case_EM_002_KL15ON_nodecheck_test():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    delay = 0
    while True:
        delay+=1
        time.sleep(1)
        check_info = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep "NOT"', True)
        check_info_1 = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c "NOT"', True)
        # if check_info == '***  sensor_center_gflags_pbox is NOT running.  ***' or not check_info:
        if check_info_1 == '0':
            logger.info('✅---case_EM_002-Node Check passed, all node online.')
            break   
        else:
            # logger.warning(f'---Check warn, Node info: {check_info.strip()}')
            if delay > 5:
                logger.error(f'❌---case_EM_002-Node Check warn, Node info: {check_info.strip()}')
                flag = False
                break  
    return flag

def case_EM_003_KL15off_processclose_test():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(20) 
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*2.log | grep 'Function groupMachineFGis in off'", True)
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*2.log | grep 'Function groupUserFunctionGroupis in off'", True)
    if all([info1, info2]):
        logger.info(f'✅---case_EM_003-KL15 off,终止进程')
        flag = True
    else:
        logger.error(f'❌---case_EM_003-KL15 off,进程未执行终止流程{info1}-{info2}-')
        flag = False
    return flag

def case_EM_004_processnamecheck_test():
    flag = True
    for idx in range(len(UserfunctionGroup_process)):
            process_name = UserfunctionGroup_process[idx]
            try:
                pids = get_process_pids(ip,process_name)
                if pids:
                    logger.info(f"进程{process_name}存在，符合预期")
                else:
                    logger.error(f"进程{process_name}不存在，不符合预期")
                    flag = False
            except Exception as e:
                logger.error(f"[测试异常],进程{process_name} | 异常: {str(e)}")  
                flag = False 
    if flag:
        logger.info(f"[✅---case_EM_004-Passed]")
    else:
        logger.error(f'❌---case_EM_004-failed')
    return flag
    
def case_EM_005_process_Autorestart():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    for cycle in range(1, CYCLE_COUNT + 1):
        logger.info(f'---------------开始测试循环 {cycle}')
        for idx in range(len(PROCESS_NAMES)):
            process_name = PROCESS_NAMES[idx]

            try:
            # 步骤1: 获取旧PID
                old_pids = get_process_pids(ip, process_name)
                logger.info(f"循环第{cycle}次，进程{process_name}的旧PID为{old_pids}")
            # 步骤2: 终止进程   
                if old_pids:
                    kill_process(ip, process_name)
            # 步骤3:等待4s
                    time.sleep(4)
            # 步骤4：检查检查是否自动拉起和进程新PID
                    new_pids = get_process_pids(ip,process_name)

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
            except Exception as e:
                logger.error(f"[测试异常]循环第{cycle}次 | 进程{process_name} | 异常: {str(e)}")    
                flag = False          
        continue
    if flag:
        logger.info(f"[✅---case_EM_005-Passed]")
    else:
        logger.error(f'❌---case_EM_005-failed')
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)  
    return flag

def case_EM_006_EM_reporting_behavior():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    log_command = "cat /log/phigent/app/rotating_log/*em-daemon*.log"
    try:
        log_content = ExecCommand(ip, log_command, True)
        if log_content is None:
            logger.error(f"❌--- {ip} - 无法获取em-daemon日志")
            flag = False 
        if not isinstance(log_content, str):
            logger.error(f"❌--- {ip} - 日志内容类型错误: {type(log_content)}")
            flag = False 
        if not log_content.strip():
            logger.error(f"❌--- {ip} - 获取的日志内容为空")
            flag = False 
        log_lines = log_content.splitlines()
    except Exception as e:
        logger.error(f"❌--- Error executing command on {ip}: {str(e)}")
        flag = False 
    pattern = r'Process: (\w+) with ID: (\d+) changed its state from (\w+) to (\w+)'
    process_data = defaultdict(lambda: {'process_name': None, 'transitions': set()})
    required_transitions = [('kIdle', 'kStarting'),('kStarting', 'kRunning')]
    for line in log_lines:
        match = re.search(pattern, line)
        if match:
            process_name = match.group(1)
            pid = match.group(2)
            from_state = match.group(3)
            to_state = match.group(4)
            if not process_data[pid]['process_name']:
                process_data[pid]['process_name'] = process_name
            process_data[pid]['transitions'].add((from_state, to_state))
    all_ok = True
    for pid, data in process_data.items():
        process_name = data['process_name']
        transitions = data['transitions']
        has_all = all(t in transitions for t in required_transitions)
        if not has_all:
            all_ok = False
            logger.error(f"❌--- Process {process_name} (PID: {pid}) on {ip} is missing transitions:")
            flag = False
            for from_state, to_state in required_transitions:
                if (from_state, to_state) not in transitions:
                    logger.error(f"❌---  - {from_state} -> {to_state}")
                    flag = False
    if all_ok:
        logger.info(f"✅---case_EM_006_All processes on {ip} have the required state transitions!")
    else:
        logger.error(f"❌---case_EM_006_Some processes on {ip} are missing required state transitions")
        flag = False
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_EM_007_EM_mainboard_valid():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    mainboard_processes = [
    "calibration_app",
    "control",
    "fusion",
    "hmi_adapter",
    "odcd",
    "fsfusion",
    "pki_mgr",
    "prediction",
    "safe_function",
    "scenerecovery",
    "vwr",
    "parking_planning",]
    
    ps_output = ExecCommand(ip, "ps -ef | grep mainboard | grep -v grep",True)

     # 检查每个进程是否在输出中
    process_status = {}

    for process in mainboard_processes:
        # 使用正则表达式进行精确匹配 (匹配整个单词)
        pattern = r'\b' + re.escape(process.lower()) + r'\b'
        is_running = bool(re.search(pattern, ps_output))
        process_status[process] = is_running
        status = "✅ 运行中" if is_running else "❌ 未运行"
        if is_running:
            logger.info(f"✅进程检查: {process.ljust(20)}")
        else:
            logger.error(f"❌进程检查: {process.ljust(20)}未运行")
            flag = False
    if flag:
        logger.info(f"[✅---case_EM_007_Passed]")
    else:
        logger.error(f'❌---case_EM_007_failed')
    return flag

def case_EM_008_EM_depends_test():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    dependencies = {
        ("adcu_update_agent", "hmi_adapter"),        # hmi_adapter 依赖 adcu_update_agent
        ("phm-daemon", "param_manager"),             # param_manager 依赖 phm-daemon
        ("diagnostic_server", "pg_phimonitor"),      # pg_phimonitor 依赖 diagnostic_server
        ("diagnostic_server", "phm-daemon")           # phm-daemon 依赖 diagnostic_server
    }
    # 一个包含多个元组的列表，每个元组表示一个依赖关系，如`(A, B)`表示A必须在B之前启动
    all_processes = set()
    for dep, dependent in dependencies:
        all_processes.add(dep)
        all_processes.add(dependent)
    # 1. 获取日志内容
    command = "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*1.log"
    log_content = ExecCommand(ip, command, True)
    # 2. 解析日志，提取进程启动时间
    process_start_times = {}  # 进程名: 最早启动时间 (datetime对象)
    # 假设日志格式示例: [I 08-26 01:35:47:870 T1557][startup_handler.cpp:485] [RTC-0000000013376][EMDaemon] Process diagnostic_server was started.
    pattern = r"\[I\s+(\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}:\d{3}).*?Process\s+([a-zA-Z0-9_\-]+)\s+was\s+started"
    for line in log_content.splitlines():
        match = re.search(pattern, line)
        if match:
            timestamp_str = match.group(1)
            process_name = match.group(2)
            if process_name not in all_processes:
                logger.error(f"跳过未监控进程: {process_name}")
                continue
            try:
                # 转换时间戳 (注意毫秒部分)
                parts = timestamp_str.rsplit(':', 1)
                if len(parts) == 2:
                    milliseconds = parts[1].zfill(3)  # 不足3位前面补零
                    timestamp_fixed = f"{parts[0]}.{milliseconds}"
                else:
                    timestamp_fixed = timestamp_str
                    logger.warning(f"时间戳缺少毫秒部分: {timestamp_str}")
                dt = datetime.strptime(timestamp_fixed, "%m-%d %H:%M:%S.%f")
                logger.debug(f"解析成功: 进程={process_name}, 时间={timestamp_fixed}")
                
                # 记录最早启动时间
                if process_name not in process_start_times:
                    process_start_times[process_name] = dt
                    logger.info(f"记录{process_name}启动时间: {dt}")
                elif dt < process_start_times[process_name]:
                    process_start_times[process_name] = dt
                    logger.info(f"更新{process_name}启动时间: {dt} (更早)")
                    
            except ValueError as e:
                logger.error(f"⚠️ 时间戳解析失败: {timestamp_str}, 错误: {str(e)}")
                continue

    all_valid = True
    print("\n===== 进程启动顺序验证 =====")
    for i, (dependency, dependent) in enumerate(dependencies, 1):
         # 检查进程时间是否存在

        if dependency not in process_start_times:
            logger.error(f"错误: 未找到进程 '{dependency}' 的启动时间")
            all_valid = False
            continue
        
        if dependent not in process_start_times:
            logger.error(f"错误: 未找到进程 '{dependent}' 的启动时间")
            all_valid = False
            continue
         # 获取启动时间
        dep_start_time = process_start_times[dependency]
        dependent_start_time = process_start_times[dependent]

        dep_time_str = dep_start_time.strftime("%m-%d %H:%M:%S") + f":{dep_start_time.microsecond // 1000:03d}"
        dependent_time_str = dependent_start_time.strftime("%m-%d %H:%M:%S") + f":{dependent_start_time.microsecond // 1000:03d}"
        
        # 检查依赖进程是否先启动
        if dep_start_time < dependent_start_time:
            result = "✅ 通过"
        else:
            result = "❌ 失败"
            all_valid = False

        print(f"{i}. {dependency.ljust(20)} -> {dependent.ljust(20)}")
        print(f"   {dependency}启动时间: {dep_time_str}")
        print(f"   {dependent}启动时间: {dependent_time_str}")
        print(f"   结果: {result}\n")

    if all_valid:
        logger.info("------✅case_EM_008——所有进程启动顺序符合依赖要求 ✅")
        flag = True
        return flag
    else:
        logger.error("❌case_EM_008——部分进程启动顺序不符合依赖要求❌")
        flag = False
        return flag

def case_EM_009010_EM_FunctionGroupState_request():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    found_all = False
    # 需要检查的关键字序列
    keywords = [
        "SetState() begin 3",
        "Activating UserFunctionGroup.Upgrading",
        "state transition from Normal to Upgrading",
        "SetState() end 3"
    ]
    timeout=50
    logger.info(f"开始监控日志，查找关键字序列...")
    found_keywords = [False] * len(keywords)  # 跟踪每个关键字的查找状态
    current_index = 0  # 当前要查找的关键字索引
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    start_time = time.time()
    # 持续监控日志直到超时或找到匹配内容
    while time.time() - start_time < timeout and not found_all:
        check_info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_em_daemon.log", True) 
        if current_index < len(keywords) and keywords[current_index] in check_info:
            logger.info(f"找到关键字 {current_index+1}/{len(keywords)}: '{keywords[current_index]}'")
            found_keywords[current_index] = True
            current_index += 1  # 移动到下一个关键字

# 如果已找到所有关键字，提前退出
            if current_index >= len(keywords):
                logger.info("所有关键字已按顺序找到")
                found_all = True
                break
    if all(found_keywords):
            logger.info(f'✅---case_EM_009010-FunctionGroupState Passed!!!')
            found_all = True
    else:
        missing_indices = [i+1 for i, found in enumerate(found_keywords) if not found]
        logger.error(f"❌---case_EM_009010-Failed-未找到所有关键字，缺失的关键字索引: {missing_indices}")
        flag = False
    return flag

def case_EM_011_em_pull_timeout(): 
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    command = f"timeout 5s cat /log/phigent/app/log_em_daemon.log | grep 'Detected enter timeout for process'"
    info = ExecCommand(ip, command, True)
    if info:
        logger.error(f'---❌-case_EM_011_EM进程拉起: 本次KL15上电存在进程拉起超时, info{info}')
        flag = False
    else:
        logger.info('---✅-case_EM_011_[通过]EM进程拉起: 本次KL15上电进程拉起正常')
    return flag

def case_EM_012_em_exit_timeout(): 
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(20)
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    command = f"timeout 5s cat /log/phigent/app/log_em_daemon*2.log | grep 'Detected exit timeout for process'"
    info = ExecCommand(ip, command, True)
    if info:
        logger.error(f'---❌case_EM_012_EM进程退出: 上次KL15下电存在进程退出超时, info{info}')
        flag = False
    else:
        logger.info('---✅-case_EM_012_ [通过]EM进程退出: 上次KL15下电进程退出正常')
        return flag

def case_EM_013_em_report_porecess_state_to_PHM(): 
    flag = True
    synctime()
    process_list = [
                    "adcu_update_agent",
                    "calibration_app",
                    "control",
                    "diagnostic_control",
                    "file_installer",
                    "fusion",
                    "hmi_adapter",
                    "odcd",
                    "pg_outpost_node",
                    "param_manager",
                    "fsfusion",
                    "parking_planning",
                    "pg_perception_node",
                    "pg_phimonitor",
                    "pki_mgr",
                    "prediction",
                    "safe_function",
                    "scenerecovery",
                    "sensor_center_camera",
                    "sensor_center_radar",
                    "sensor_center_rtk",
                    "vwr",
                    ]
    try:
        info = ExecCommand(ip, "cat /log/phigent/app/log_phm-daemon.log | grep 'Receive Process state'", True)
        logger.info(f"获取到的日志内容长度: {len(info)} 字符")
    except Exception as e:
        logger.error(f"Error executing command: {str(e)}")
        flag = False
        return flag

    pattern_str = r'Receive Process state, name :([\w_]+) state :4'
    compiled_pattern = re.compile(pattern_str)
    
    # 创建进程状态字典，初始值设为False
    process_status = {process: False for process in process_list}
    
    # 单次遍历日志检查所有进程
    for line in info.splitlines():
        match = compiled_pattern.search(line)
        if match:
            process_name = match.group(1)
            if process_name in process_status:
                process_status[process_name] = True  # 标记进程为找到

    # 检查并记录结果
    missing_processes = []
    for process, found in process_status.items():
        if found:
            logger.info(f"✅ 找到进程: {process}")
        else:
            logger.error(f"❌ 缺失进程: {process}")
            missing_processes.append(process)
            flag = False  # 有缺失则测试失败

    # 最终结果汇总
    if not missing_processes:
        logger.info("✅case_EM_013_[通过] 所有进程状态4日志均存在")
    else:
        logger.error("❌case_EM_013_[失败] 缺失进程状态4日志:")
        for mp in missing_processes:
            logger.error(f"  - {mp}")
            flag = False
    
    return flag  # 返回测

def case_EM_014_em_pullup_threads_in_parallel(): 
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    command = f"cat /log/phigent/app/log_em_daemon.log | grep 'Starting StartupConfiguration 0'"
    info = ExecCommand(ip, command, True)
    logger.info(f"获取到的日志内容: {len(info.splitlines())} 行")

    timestamp_pattern = r'\[I (\d{2}-\d{2} \d{2}:\d{2}:\d{2}:\d{3}) T\d+\]'
    timestamps = []
    current_year = datetime.now().year

    # 从日志中提取所有时间戳
    for line in info.splitlines():
        match = re.search(timestamp_pattern, line)
        if match:
            timestamp_str = match.group(1)
            # 将时间字符串转换为datetime对象（年份使用当前年）
            try:
                dt = datetime.strptime(f"{current_year}-{timestamp_str}", "%Y-%m-%d %H:%M:%S:%f")
                timestamps.append(dt)
            except ValueError as e:
                logger.warning(f"时间戳转换错误: {timestamp_str} - {str(e)}")

    parallel_found = False

    for i in range(len(timestamps) - 5):
        group = timestamps[i:i+6]
        intervals = []

        for j in range(1, len(group)):
            delta = (group[j] - group[j-1]).total_seconds() * 1000  # 转换为毫秒
            intervals.append(delta)

        # 检查所有间隔是否都在3ms以内
        if all(0 <= interval <= 3 for interval in intervals):
            process_names = []
            for line in info.splitlines()[i:i+6]:
                proc_match = re.search(r'process_name=(\w+)', line)
                if proc_match:
                    process_names.append(proc_match.group(1))
            logger.info("✅---case_EM_014_[PASS] 发现6个并行拉起的线程:")
            logger.info(f"  时间范围: {group[0].strftime('%H:%M:%S:%f')[:-3]} 到 {group[-1].strftime('%H:%M:%S:%f')[:-3]}")
            parallel_found = True
            break

    if not parallel_found:  
        if timestamps:
            first_time = timestamps[0]
            last_time = timestamps[-1]
            total_duration = (last_time - first_time).total_seconds() * 1000     
            logger.error(f"❌---case_EM_014_[FAIL] 未找到6个并行拉起的线程")
            logger.info(f"  首尾时间差: {total_duration:.3f}ms")
        else:
            logger.error(f"❌---case_EM_014_[FAIL] 未找到有效时间戳")
        flag = False
    return flag

def case_EM_015_em_terminated_threads_in_parallel(): 
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(20)
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    command = f"timeout 5s cat /log/phigent/app/log_em_daemon*2.log | grep 'Terminating Startup'"
    info = ExecCommand(ip, command, True)
    logger.info(f"获取到的日志内容: {len(info.splitlines())} 行")

    timestamp_pattern = r'\[I (\d{2}-\d{2} \d{2}:\d{2}:\d{2}:\d{3}) T\d+\]'
    timestamps = []
    current_year = datetime.now().year
    # 从日志中提取所有时间戳
    for line in info.splitlines():
        match = re.search(timestamp_pattern, line)
        if match:
            timestamp_str = match.group(1)
            # 将时间字符串转换为datetime对象（年份使用当前年）
            try:
                dt = datetime.strptime(f"{current_year}-{timestamp_str}", "%Y-%m-%d %H:%M:%S:%f")
                timestamps.append(dt)
            except ValueError as e:
                logger.warning(f"时间戳转换错误: {timestamp_str} - {str(e)}")

    parallel_found = False

    for i in range(len(timestamps) - 5):
        group = timestamps[i:i+6]
        intervals = []

        for j in range(1, len(group)):
            delta = (group[j] - group[j-1]).total_seconds() * 1000  # 转换为毫秒
            intervals.append(delta)

        # 检查所有间隔是否都在3ms以内
        if all(0 <= interval <= 3 for interval in intervals):
            process_names = []
            for line in info.splitlines()[i:i+6]:
                proc_match = re.search(r'process_name=(\w+)', line)
                if proc_match:
                    process_names.append(proc_match.group(1))
            logger.info("✅---case_EM_015_[PASS] 发现6个并行终止的线程:")
            logger.info(f"  时间范围: {group[0].strftime('%H:%M:%S:%f')[:-3]} 到 {group[-1].strftime('%H:%M:%S:%f')[:-3]}")
            parallel_found = True
            break

    if not parallel_found:  
        if timestamps:
            first_time = timestamps[0]
            last_time = timestamps[-1]
            total_duration = (last_time - first_time).total_seconds() * 1000     
            logger.error("❌---case_EM_015_[FAIL] 未找到6个并行终止的线程")
            logger.info(f"  首尾时间差: {total_duration:.3f}ms")
        else:
            logger.error("❌---case_EM_015_[FAIL] 未找到有效时间戳")
        flag = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    return flag

def case_EM_016_em_restart_fileinstall_in_datereturn_to_normal(): 
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    # 初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.5) 
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---") 
    time.sleep(5)
    old_pid = ExecCommand(ip, "pidof file_installer", True) 
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(10)
    check_info = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'DataReturn To Normal Enter Success'", True) 
    if check_info and "DataReturn To Normal Enter Success" in check_info:
        logger.info(f'DataReturn模式切换到Normal模式!!!')
    new_pid = ExecCommand(ip, "pidof file_installer", True) 
    if new_pid != old_pid:
        logger.info(f"✅---case_EM_016_[PASS] DataReturn模式切换到Normal模式,fileinstall进程会被重新拉起")
    else:
        logger.error(f"❌ ---case_EM_016_[FAIL] DataReturn模式切换到Normal模式,fileinstall进程未被重新拉起{new_pid}-{old_pid}")
        flag = False
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    time.sleep(30)
    return flag
    
def case_EM_017_em_source_state_to_target_state_validcheck(): 
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    SshShell(ip, ["sed -i'' -e 's/\"source_state\": \"DataReturn\",/\"source_state\": \"Normal\",/' -e 's/\"target_state\": \"Normal\"/\"target_state\": \"Upgrading\"/' /app/phigent/em-config/etc/file_installer/execution_manifest.json"])
    ExecCommand(ip, "sync", True) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    synctime()
    old_pid = ExecCommand(ip, "pidof file_installer", True) 
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    timeout=8
    end_time = time.time() + timeout
    # 持续监控日志直到超时或找到匹配内容
    while time.time() < end_time:
        check_info = ExecCommand(ip, "timeout 5s tail -f /log/mcu/message | grep 'Normal To Upgrating Enter Success", True) 
        if check_info and "Normal To Upgrating Enter Success" in check_info:
            logger.info(f'normal模式切换到Upgrating模式!!!')
            break
    new_pid = ExecCommand(ip, "pidof file_installer", True) 
    if new_pid != old_pid:
        logger.info(f"✅ ---case_EM_017_[PASS] source_state_to_target_state_validcheck")
    else:
        logger.error(f"❌ ---case_EM_017_[FAIL] source_state_to_target_state_validcheck is NG{new_pid}-{old_pid}")
        flag = False
    SshShell(ip, ["sed -i'' -e 's/\"source_state\": \"Normal\",/\"source_state\": \"DataReturn\",/' -e 's/\"target_state\": \"Upgrading\"/\"target_state\": \"Normal\"/' /app/phigent/em-config/etc/file_installer/execution_manifest.json"])
    ExecCommand(ip, "sync", True) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    return flag

def case_EM_018_em_startup_priority_validcheck_default():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    command = f"timeout 5s cat /log/phigent/app/log_em_daemon.log | grep 'Starting StartupConfiguration'"
    info = ExecCommand(ip, command, True)
    logger.info(f"获取到的日志内容: {len(info.splitlines())} 行") 
    camera_timestamp = None
    perception_timestamp = None
    for line in info.strip().split('\n'):
        if 'process_name=sensor_center_camera' in line:
            match = re.search(r'\[RTC-(\d{13})\]', line)
            if match:
                camera_timestamp = int(match.group(1))
        # 匹配pg_perception_ node进程（注意空格）
        elif 'process_name=pg_perception_node' in line:
            match = re.search(r'\[RTC-(\d{13})\]', line)
            if match:
                perception_timestamp = int(match.group(1))
    if camera_timestamp <= perception_timestamp:
        logger.info("✅ [PASS] case_EM_018_em_startup_priority_validcheck_default")
    else:
        logger.error("❌ [FAIL] case_EM_018_em_startup_priority_validcheck_default；{camera_timestamp} 大于 {perception_timestamp}")
        flag = False
    return flag

def case_EM_019_em_startup_priority_validcheck():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    SshShell(ip, ["sed -i'' -e 's/\"startup_priority\":99/\"startup_priority\":98/' /app/phigent/em-config/etc/sensor_center_cam/execution_manifest.json"])
    SshShell(ip, ["sed -i'' -e 's/\"startup_priority\":98/\"startup_priority\":99/' /app/phigent/em-config/etc/perception/execution_manifest.json"])
    ExecCommand(ip, "sync", True) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    synctime()
    command = f"cat /log/phigent/app/log_em_daemon.log | grep 'Starting StartupConfiguration 0'"
    info = ExecCommand(ip, command, True)
    logger.info(f"获取到的日志内容: {len(info.splitlines())} 行") 

    camera_timestamp = None
    perception_timestamp = None

    for line in info.strip().split('\n'):
        if 'process_name=sensor_center_camera' in line:
            match = re.search(r'\[RTC-(\d{13})\]', line)
            if match:
                camera_timestamp = int(match.group(1))
        # 匹配pg_perception_ node进程（注意空格）
        elif 'process_name=pg_perception_node' in line:
            match = re.search(r'\[RTC-(\d{13})\]', line)
            if match:
                perception_timestamp = int(match.group(1))
    if camera_timestamp >= perception_timestamp:
        logger.info("✅ ---case_EM_019_[PASS] startup_priority_validcheck is ok")
        SshShell(ip, ["sed -i'' -e 's/\"startup_priority\":98/\"startup_priority\":99/'  /app/phigent/em-config/etc/sensor_center_cam/execution_manifest.json"])
        SshShell(ip, ["sed -i'' -e 's/\"startup_priority\":99/\"startup_priority\":98/'  /app/phigent/em-config/etc/perception/execution_manifest.json"])
        ExecCommand(ip, "sync", True) 
    else:
        logger.error("❌ ---case_EM_019_[FAIL] startup_priority_validcheck is NG，camera_timestamp is{camera_timestamp};perception is{perception_timestamp}")
        flag = False
    return flag
    
def case_EM_020_em_exist_restart_enabled_validcheck():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info = ExecCommand(ip, "cat /app/phigent/em-config/etc/pki_mgr/execution_manifest.json | grep '\"exist_restart_enabled\": true'", True) 
    if info:
        SshShell(ip, ["sed -i'' -e 's/\"exist_restart_enabled\": true/\"exist_restart_enabled\": false/' /app/phigent/em-config/etc/pki_mgr/execution_manifest.json"])
        ExecCommand(ip, "sync", True) 
        ExecCommand(ip, "reboot", True) 
        time.sleep(30)
        command =f"ps -ef | grep -v grep | grep 'pki_mgr' | awk '{{print $2}}'"
        old_pid = ExecCommand(ip, command,True)
        kill_cmd = f"kill -9 {old_pid}"
        ExecCommand(ip, kill_cmd, True)     
        time.sleep(5)
        new_pid = ExecCommand(ip, command, True) 
        if not new_pid or new_pid.strip() == "":
            logger.info("✅ ---case_EM_020_[PASS] em_exist_restart_enabled_validcheck is ok")
        else:
            logger.error("❌ ---case_EM_020_[FAIL] em_exist_restart_enabled_validcheck is NG")
            flag = False
    SshShell(ip, ["sed -i'' -e 's/\"exist_restart_enabled\":fasle/\"exist_restart_enabled\":true/'  /app/phigent/em-config/etc/pki_mgr/execution_manifest.json"])
    ExecCommand(ip, "sync", True)
    ExecCommand(ip, "reboot", True)
    return flag

def case_EM_021_em_restart_PHM_and_report_porecess_state():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    command =f"ps -ef | grep -v grep | grep 'phm-daemon' | awk '{{print $2}}'"
    old_pid = ExecCommand(ip, command,True)
    kill_cmd = f"kill -9 {old_pid}"
    ExecCommand(ip, kill_cmd, True)   
    time.sleep(5)
    new_pid = ExecCommand(ip, command, True) 
    if new_pid != old_pid:
        logger.info(f"✅ ---case_EM_021_[PASS] case_EM_021_em_restart-PHM进程异常终止后，EM重新拉起PHM进程,新进程号 {new_pid} ")
    else:
        logger.error("❌---case_EM_021_ [FAIL] PHM进程异常终止后，EM未重新拉起PHM进程")
        flag = False
    return flag
    
def case_EM_023_em_process_abnormal_not_change_other_process():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "mv /app/phigent/em-config/etc/fusion /app/phigent/em-config/etc/fusion.bak", True)
    ExecCommand(ip, "sync", True)
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    synctime()
    check_info = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep "NOT"', True)
    check_info_1 = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c "NOT"', True)
    if check_info_1 == '1':
        if "fusion.dag is NOT running" in check_info:
            logger.info('✅---case_EM_023__em_process_abnormal_not_change_other_process passed.')
        else:
            logger.error(f"❌---case_EM_023_ [FAIL]其他进程异常信息{check_info}")
            flag = False
    ExecCommand(ip, "mv /app/phigent/em-config/etc/fusion.bak /app/phigent/em-config/etc/fusion", True)
    ExecCommand(ip, "sync", True)
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    return flag

def case_EM_024_em_pullup_VWR():
    flag = True 
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(20)
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    check_info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*2.log | grep 'Sending signal 9 to vwr'", True) 
    if check_info:
        logger.info(f'✅ case23_em_pullup_VWR Passed!!!')
    else:
        logger.error("❌ [FAIL] case23_em_pullup_VWR is NG")
        flag = False
    return flag

def case_EM_025_em_processcheck_on_Sentrystate():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime() 
    check_success = False
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    test_car_wake_up.SendNM(chn_handle, 0x278, [0x00, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=0.1)
    test_car_wake_up.SendNM(chn_handle, 0x2A3, [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=0.1)
    test_car_wake_up.SendNM(chn_handle, 0x2C1, [0x03, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=0.1)
    logger.info(f"---触发哨兵模式应用报文条件---")
    check_info = ExecCommand(ip, "timeout 6s tail -f /log/mcu/message | grep -m 1 'Normal To Sentry Enter Success'", True) 
    if check_info and "Normal To Sentry Enter Success" in check_info:
        logger.info(f'Normal模式切换到Sentry模式!!')
        check_success = True 
    time.sleep(0.5)
       
    # 如果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Sentry]
        if not check_processes(ip, expected):
            logger.error("Sentry模式进程检查失败")
            flag = False
        else:
            logger.info(f'✅ case24_em_processcheck_on_Sentrystate Passed!!!')
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ Normal模式切换到Sentry模式 NG!!!, {error_detail}')
        flag = False
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(20) 
    return flag

def case_EM_026_em_processcheck_on_Calibrationstate():
    check_success = False
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(40) 
    synctime()
    diag = CANDiagnostic()
    diag.__init__()
    time.sleep(2) 
    diag.run_diagnostic_sequence()
    diag.cali_req()
    diag.shutdown()
        #检查模式切换结果
    timeout=5
    end_time = time.time() + timeout
    # 持续监控日志直到超时或找到匹配内容
    while time.time() < end_time and not check_success:
        check_info = ExecCommand(ip, "grep -m 1 'Normal To Calibration Enter Success' /log/mcu/message", True) 
        if check_info and "Normal To Calibration Enter Success" in check_info:
            logger.info(f'normal模式切换到Calibration模式!')
            check_success = True 
            break
        time.sleep(0.5)

    # 如果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Calibration]
        if not check_processes(ip, expected):
            logger.error("Calibration进程检查失败")
            flag = False 
        else:
            logger.info(f'✅ case26_em_processcheck_on_Calibrationstate Passed!!!')   
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ Normal模式切换到Calibration模式失败, {error_detail}')
        flag = False

    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(20) 
    return flag

def case_EM_027_em_processcheck_on_Datareturnstate():
    flag = True 
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    check_success = False
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    # 初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.1)
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    check_info = ExecCommand(ip, "timeout 5s tail -f /log/mcu/message | grep 'Normal To DataReturn Enter Success'", True) 
    if check_info and "Normal To DataReturn Enter Success" in check_info:
        logger.info(f'normal模式切换到datareturn模式!!')
        check_success = True 
    time.sleep(0.5)  
    # 如果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.DataReturn]
        if not check_processes(ip, expected):
            logger.error("必要进程检查失败")
            flag = False
        else:
            logger.info(f'✅ case27_em_processcheck_on_Datareturnstate Passed!!')   
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ Normal模式切换到DataReturn模式失败, {error_detail}')
        flag = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_EM_028_etc_doesnot_exist():
    flag = True 
    SshShell(ip, ['cd /app/phigent/em-config','mv etc etc.bak','sync','rm -rf /log/*']) 
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info = ExecCommand(ip, "ls /log/phigent/app/rotating_log | grep -c 'em-daemon'", True) 
    if int(info) != 5:
        logger.error(f'---❌case_EM_028_ EM未被系统拉起5次，实际存在{info}个log')
        flag = False
    else:
        logger.info(f'---✅ 被系统拉起5次，生成5个log文件,测试ok')
        info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_em_daemon.log | grep 'FunctionGroup  is destroyed'", True) 
        if info1:
            logger.info(f'---✅ case_EM_028_EMlog打印未找到etc文件夹，初始化失败，测试ok')
        else:
            logger.error('---❌ EM未打印初始化失败信息')
            flag = False
    SshShell(ip, ['cd /app/phigent/em-config','mv etc.bak etc','sync']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_EM_029_machine_manifest_doesnot_exist():
    flag = True 
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    SshShell(ip, ['cd /app/phigent/em-config','mv machine_manifest.json machine_manifest.json.bak','sync']) 
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info = ExecCommand(ip, "ls /log/phigent/app/rotating_log | grep -c 'em-daemon'", True) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_em_daemon.log | grep 'Error opening manifest/app/phigent/em-config/machine_manifest.json'", True) 
    
    if int(info) != 5:
        logger.error(f'---❌ EM未被系统拉起5次，实际存在{info}个log')
        flag = False
    else:
        logger.info(f'---machine_manifest_doesnot_exist,EM被系统拉起5次，生成5个log文件,测试ok')
    if info1:
        logger.info(f'---✅ case_EM_029_EM log打印未找到machine_manifest.json文件，测试ok')
    else:
        logger.error(f'---❌ EM未打印初始化失败信息')
        flag = False
    SshShell(ip, ['cd /app/phigent/em-config','mv machine_manifest.json.bak machine_manifest.json','sync']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_EM_030_platform_process_doesnot_exist():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    process = [5,7,8,9,9]   #加上非EM   拉起的5个进程
    for i, proc in enumerate(platform_process):
        print(f"\n=== Processing {proc} ({i+1}/{len(platform_process)}) ===")
        SshShell(ip, [f"cd /app/phigent/em-config/etc",f"mv {proc} {proc}.bak",'sync'])
        ExecCommand(ip, "reboot", True) 
        time.sleep(40) 
        synctime() 
        #修改check-j6e_node_processes.sh内容，只检查平台级进程和EM拉起的进程，其他进程注释掉
       
        check_info = ExecCommand(ip, "bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep 'is running'", True)
        check_info_1 = ExecCommand(ip, "bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c 'is running'", True)
        if int(check_info_1) == process[i]:
            logger.info(f'✅---case_EM_030_修改平台级进程名{proc}后，expected process Check passed----')
            logger.info(f'Node info: {check_info.strip()}')
        else:
            logger.error(f'❌--case_EM_030_-Node Check warn, Node info: {check_info.strip()}；{check_info_1},{process[i]}')
            flag = False
        SshShell(ip, [f"cd /app/phigent/em-config/etc",f"mv {proc}.bak {proc}",'sync'])
        ExecCommand(ip, "reboot", True) 
        time.sleep(40) 
    return flag

def case_EM_031_UserfunctionGroup_process_doesnot_exist():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    for i, proc in enumerate(UserfunctionGroup_process):
        print(f"\n=== Processing {proc} ({i+1}/{len(UserfunctionGroup_process)}) ===")
        SshShell(ip, [f"cd /app/phigent/em-config/etc",f"mv {proc} {proc}.bak",'sync'])
        ExecCommand(ip, "reboot", True) 
        time.sleep(30) 
        synctime()
        check_info = ExecCommand(ip, "bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep 'is NOT running'", True)
        check_info_1 = ExecCommand(ip, "bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c 'is NOT running'", True)
        # if int(check_info_1) == 1 and "{proc}" in check_info:
        if int(check_info_1) == 1:
            logger.info(f'✅---case_EM_031_expected process Check passed---Node info: {check_info.strip()}')
        else:
            logger.error(f'❌--case_EM_031_-Node Check warn, Node info: {check_info.strip()}-{check_info_1}不等于1')
            flag = False
        SshShell(ip, [f"cd /app/phigent/em-config/etc",f"mv {proc}.bak {proc}",'sync'])
        ExecCommand(ip, "reboot", True) 
        time.sleep(30) 
    return flag

def case_EM_032_emconfig_doesnot_exist():
    flag = True 
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    SshShell(ip, ['cd /app/phigent','mv em-config em-config.bak','sync','rm -rf /log/*']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    for idx in range(len(emconfig_PROCESS_NAMES)):
            process_name = emconfig_PROCESS_NAMES[idx]
            try:
                pids = get_process_pids(ip,process_name)
                if pids:
                    logger.info(f"❌--case_EM_032_-进程{process_name}正常运行,PID为{pids}，不符合预期，测试NG")
                    flag = False
                else:
                    logger.error(f"✅---case_EM_032_进程{process_name}未拉起,PID为空")
            except Exception as e:
                logger.error(f"[测试异常],进程{process_name} | 异常: {str(e)}")  
                flag = False 
    info = ExecCommand(ip, "ls /log/phigent/app/rotating_log | grep -c 'em-daemon'", True) 
    if int(info) != 5:
        logger.error(f'---❌ EM未被系统拉起5次，实际存在{info}个log')
        flag = False
    else:
        logger.info(f'---✅ emconfig_doesnot_exist,EM被系统拉起5次，生成5个log文件,测试ok')
    SshShell(ip, ['cd /app/phigent','mv em-config.bak em-config','sync'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_EM_033_process_startup_timeout():
    flag = True 
    SshShell(ip, ["sed -i'' -e 's/\"enter_timeout_ms\": 5000,/\"enter_timeout_ms\": 10,/' /app/phigent/em-config/etc/pki_mgr/execution_manifest.json"])
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "sync", True) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(40) 
    synctime()
    check_info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*2.log | grep 'Sending signal 15 to pki_mgr'", True) 
    check_info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/em-daemon*2.log | grep 'Can't set function group state'", True) 
    if check_info and check_info1:
        logger.info(f'✅---case_EM_033_pki_mgr process_startup_timeout passed----')
    else:
        logger.error(f'❌---case_EM_033_pki_mgr process_startup_timeout NG-{check_info}-{check_info1}-')
        flag = False
    SshShell(ip, ["sed -i'' -e 's/\"enter_timeout_ms\": 10,/\"enter_timeout_ms\": 5000,/' /app/phigent/em-config/etc/pki_mgr/execution_manifest.json"])
    ExecCommand(ip, "sync", True) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag
    
def case_EM_034_EM_exits_abnormally():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    command =f"ps -ef | grep -v grep | grep './bin/em-daemon ' | awk '{{print $2}}'"
    old_pid = ExecCommand(ip, command,True)
    kill_cmd = f"kill -9 {old_pid}"
    ExecCommand(ip, kill_cmd, True)     
    time.sleep(10)
    new_pid = ExecCommand(ip, command, True) 
    if new_pid:
        logger.info("---EM被重新拉起")
    else:
        logger.error("未被重新拉起")
        flag = False
    check_info = ExecCommand(ip, "bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep 'is running'", True)
    check_info_1 = ExecCommand(ip, "bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c 'is running'", True)
    if check_info_1 == '10':
        logger.info(f'✅--- case_EM_034[PASS] expected process Check passed----')
        logger.info(f'Node info: {check_info.strip()}')
    else:
        logger.error(f'❌---case_EM_034[Node Check warn, Node info: {check_info.strip()}')
        flag = False
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

# /app/phigent/em-config/etc下进程目录缺失（machine平台级进程）
def precodition():
    case_result = True

    logger.info(f'---------------台架EM中间件全用例测试---------------')
    SshShell(ip, ['systemctl start appfs'])
    SshShell(ip, ["sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/sm-daemon/config/sm_daemon_log.json"])
    SshShell(ip, ["sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/phm-daemon/etc/phm_daemon_log.json"])
    SshShell(ip, ["sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/em-daemon/config/em_daemon_log_conf.json"])
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    synctime()
    return case_result

@pytest.mark.parametrize("case_func, expected", [
    # (precodition, True),
    # # (case_EM_001_MachineFG_test, True),
    # (case_EM_002_KL15ON_nodecheck_test, True),
    # (case_EM_003_KL15off_processclose_test, True),
    # (case_EM_004_processnamecheck_test, True),
    # (case_EM_005_process_Autorestart, True),
    # (case_EM_006_EM_reporting_behavior, True),
    # (case_EM_007_EM_mainboard_valid, True),
    # (case_EM_008_EM_depends_test, True),
    # (case_EM_009010_EM_FunctionGroupState_request, True),
    # (case_EM_011_em_pull_timeout, True),
      (case_EM_012_em_exit_timeout, True),
    # (case_EM_013_em_report_porecess_state_to_PHM, True),
    # (case_EM_014_em_pullup_threads_in_parallel, True),
    # (case_EM_015_em_terminated_threads_in_parallel, True),
    # (case_EM_016_em_restart_fileinstall_in_datereturn_to_normal,  True),
    # (case_EM_017_em_source_state_to_target_state_validcheck, True),
    # (case_EM_018_em_startup_priority_validcheck_default, True),
    # (case_EM_019_em_startup_priority_validcheck, True),
    # (case_EM_020_em_exist_restart_enabled_validcheck, True),
    # (case_EM_021_em_restart_PHM_and_report_porecess_state, True),
    # (case_EM_023_em_process_abnormal_not_change_other_process, True),
    # (case_EM_024_em_pullup_VWR, True),
    # (case_EM_025_em_processcheck_on_Sentrystate, True),
    # (case_EM_026_em_processcheck_on_Calibrationstate, True),
    # (case_EM_027_em_processcheck_on_Datareturnstate, True),
    # (case_EM_028_etc_doesnot_exist,True),
    # (case_EM_029_machine_manifest_doesnot_exist,True),
    # (case_EM_030_platform_process_doesnot_exist,True),
    # (case_EM_031_UserfunctionGroup_process_doesnot_exist,True),
    # (case_EM_032_emconfig_doesnot_exist,True),
    (case_EM_033_process_startup_timeout,True),
    # (case_EM_034_EM_exits_abnormally,True),
])


def test_EM(case_func, expected):
    print()
    try:
        assert case_func() == expected
    except AssertionError:
        current_time = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
        download_app_log(ip, f'{current_time}')
        # download_app_log(ip, f'{case_func}_{current_time}')
        # SshShell(ip, ['rm -rf /log/*'])
        # ExecCommand(ip, "reboot", True) 
        # time.sleep(30) 
        raise 