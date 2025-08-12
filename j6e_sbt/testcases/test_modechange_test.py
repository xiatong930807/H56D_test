import pytest
import threading
import sys
import os
import re
import test_car_wake_up
import time
current_file_path = os.path.abspath(__file__)
project_root = os.path.dirname(os.path.dirname(current_file_path))
sys.path.insert(0, project_root)
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
# from interface.uds import *
from tools.can_zlg.zlgcan import *
from interface.ZLG_control import *
from interface.power_control import*
from interface.serialLog_control import SerialLogger
from interface.relay_control import RelayController
from enum import Enum
from typing import List, Dict,Tuple
from interface.ssh_script import *
port = 'COM6'


ip = "ADCU_B_1000_T4"
reset_times = 500
zcanlib = ZCAN()
serial_com = args['serial_com_mcu']
# 全局线程管理变量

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
                           "adcu_update_agent",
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

def synctime():
    SshShell(ip, ['pkill -15 -f ptp4l',
                        'pkill -15 -f phc2sys'])
    modify_datetime(ip)
    time.sleep(10)
    logger.info(f"开启时间同步")


# 修改进程检查逻辑---------------------------------------------
def check_processes(ip: str, expected: List[str]) -> Tuple[bool, List[str]]:
    missing = []
    try:
        ps_output = ExecCommand(ip,"ps aux",True)
        if not ps_output:
            logger.error("获取进程列表失败: 返回空值")
            return (False, ["获取进程列表失败"])
        running_processes = []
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
            if not found:
                logger.error(f"❌ 未找到预期进程: {expected_cmd}")
                missing.append(expected_cmd)
        if not missing:
            logger.info("✅ 所有预期进程检查 Passed")
            return (True, [])
        else:
            logger.error(f"缺失 {len(missing)} 个进程: {missing}")
            return (False, missing) 
    except Exception as e:
        logger.exception("进程检查发生异常")
        return (False, [f"检查异常: {str(e)}"])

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

def EOL_Process(polling_flag):
    controller = CANDeviceController()
    controller.open_device()
    controller.open_chn0()
    controller.start()
    time.sleep(0.1)
    try:

        if polling_flag:
            steps = [
                # (描述, 发送数据, 期望响应长度, 种子提取位置, 是否需要轮询)
                ("进入扩展会话", [0x02, 0x10, 0x03], None, None, False),
                ("请求种子", [0x02, 0x27, 0x01], 6, slice(2,6), False),
                ("发送密钥", None, None, None, False),  # 特殊步骤，需要动态生成
                ("检查车辆状态", [0x04, 0x31, 0x01, 0x74, 0x02], None, None, False),
                ("查看车辆状态结果", [0x04, 0x31, 0x03, 0x74, 0x02], None, None, False),
                ("开始切换标定模式", [0x04, 0x31, 0x01, 0x74, 0x03], None, None, False),
                ("启动标定", [0x04, 0x31, 0x01, 0x74, 0x04], None, None, False),
                ("查询标定结果", [0x04, 0x31, 0x03, 0x74, 0x04], None, None, True),  # 需要轮询
            ]
        else:
            steps = [
                # (描述, 发送数据, 期望响应长度, 种子提取位置, 是否需要轮询)
                ("进入扩展会话", [0x02, 0x10, 0x03], None, None, False),
                ("请求种子", [0x02, 0x27, 0x01], 6, slice(2,6), False),
                ("发送密钥", None, None, None, False),  # 特殊步骤，需要动态生成
                ("检查车辆状态", [0x04, 0x31, 0x01, 0x74, 0x02], None, None, False),
                ("查看车辆状态结果", [0x04, 0x31, 0x03, 0x74, 0x02], None, None, False),
                ("开始切换标定模式", [0x04, 0x31, 0x01, 0x74, 0x03], None, None, False),
                ("启动标定", [0x04, 0x31, 0x01, 0x74, 0x04], None, None, False),
              
            ]

        
        def poll_calibration_result(desc, data, max_attempts=22):
            """轮询标定结果"""
            logger.info(f"执行步骤: {desc}")
            for _ in range(max_attempts):
                controller.frame_cache.clear()               
                logger.info(f"第{_+1}次查询结果中...")
                controller.send_frame(0x774, data=data)
                success, response = controller.check_77c_response()
                
                if not success:
                    logger.error(f"{desc}失败: 未收到响应")
                    return False, False  # (是否继续流程, 是否成功)
                
                hex_str = ' '.join([f"{x:02X}" for x in response])
                logger.info(f"响应数据: {hex_str}")
                
                if response[0] == 0x7F:
                    error_code = response[2]
                    logger.error(f"{desc}失败，错误码: 0x{error_code:02X}")
                    return False, False
                
                status = response[4] if len(response) > 4 else None
                if status == 0x00:  # 标定成功
                    logger.info("标定成功，继续后续步骤")
                    return True, True
                elif status == 0x04:  # 标定失败
                    logger.error("标定失败")
                    return True, False
                elif status == 0x01:  # 标定进行中
                    logger.info("标定进行中...")
                    time.sleep(1)
                else:
                    logger.warning(f"未知状态码: 0x{status:02X}")
                    time.sleep(1)
            
            logger.error("标定结果查询超时")
            return False, False

        seed = None
        key = None
        
        for step in steps:
            desc, data, expected_len, seed_slice, needs_polling = step
            controller.frame_cache.clear()
            try:
                if needs_polling:
                    should_continue, is_success = poll_calibration_result(desc, data)
                    if not should_continue:
                        return is_success  # 如果轮询失败或标定失败，直接返回
                    continue  # 标定成功，继续后续步骤
                
                # 特殊处理发送密钥步骤
                if desc == "发送密钥":
                    if seed is None:
                        logger.error("未获取到种子，无法生成密钥")
                        return False
                    key = generate_key(seed)
                    data = [0x06, 0x27, 0x02] + list(key)
                
                logger.info(f"执行步骤: {desc}")
                controller.send_frame(0x774, data=data)
                success, response = controller.check_77c_response()
                
                if not success:
                    logger.error(f"{desc}失败: 未收到响应")
                    msgs, msg_count = controller.zcanlib.Receive(controller.chn_handle, 100)
                    if msg_count > 0:
                        logger.info(f"硬件直接收到{msg_count}帧")
                    # return False
                    
                hex_str = ' '.join([f"{x:02X}" for x in response])
                logger.info(f"响应数据: {hex_str}")
                
                # 检查否定响应
                if response[0] == 0x7F:
                    error_code = response[2]
                    logger.error(f"{desc}失败，错误码: 0x{error_code:02X}")
                    return False
                    
                # 提取种子（如果该步骤需要）
                if seed_slice is not None:
                    seed = bytes(response[seed_slice])
                    logger.debug(f"获取到种子: {seed.hex()}")
                
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"{desc}执行异常: {str(e)}")
                return False       
        logger.info("标定流程完成")
        return True
    finally:
        controller.stop()
        controller.close_device()


def Normal_to_Calibration():
    check_success = False
    flag = True
    time.sleep(15) 
    synctime()
    EOL_Process(False)
    timeout=2
    end_time = time.time() + timeout
    # 持续监控日志直到超时或找到匹配内容
    while time.time() < end_time and not check_success:
        check_info = ExecCommand(ip, "grep -m 1 'Normal To Calibration Enter Success' /log/mcu/message", True) 
        if check_info and "Normal To Calibration Enter Success" in check_info:
            logger.info(f'✅ normal模式切换到Calibration模式 Passed!!!')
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
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ Normal模式切换到Calibration模式失败, {error_detail}')
        flag = False

    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def Calibration_to_Normal(mcu_serial_log):
    flag = True
    check_success = False
    synctime()
    EOL_Process(True)

    start_time = time.time()
    try:
        with open(mcu_serial_log, 'r', encoding='utf-8', errors='ignore') as file:
            # 定位到文件末尾
            file.seek(0, os.SEEK_END)
            last_position = file.tell()

            while time.time() - start_time < 15:
                current_position = file.tell()
                file.seek(0, os.SEEK_END)
                end_position = file.tell()
                if end_position > current_position:
                    # 回到上次读取位置并获取新内容
                    file.seek(last_position)
                    new_content = file.read(end_position - last_position)
                    last_position = end_position
                    target_string="Calibration To Normal Enter Success"
                    if  target_string in new_content:
                        end_time = time.time()
                        time_interval = end_time - start_time
                        if 0 <= time_interval <= 5:
                            logger.info(f"✅ Calibration To Normal时间间隔符合要求: {time_interval:.2f}s")
                        else:
                            logger.warning(f"⚠️ Calibration To Normal时间间隔超出范围: {time_interval:.2f}s")

                        logger.info(f'✅ Calibration To Normal Enter Passed!!!')
                        check_success = True 
                        flag = True
                        break
                    else:
                    # 没有新内容时短暂休眠
                        time.sleep(0.1)
                        flag = False
    except Exception as e:
        logger.error(f"读取日志时出错: {str(e)}")
        flag = False
    if not flag:
        logger.error(f'❌ Calibration To Normal Enter Success NG!!!,当前模式: {get_current_systemmode()}')

    #检查进程状态
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Normal]
        check_processes(ip,expected) 
    logger.info("准备重启系统...")   
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def normal_to_datareturn():
    """测试KL15关闭触发DataReturn模式""" 
    flag = True 
    check_success = False
    synctime()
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
    check_info = ExecCommand(ip, "timeout 5s tail -f /log/mcu/message | grep -m 1 'Normal To DataReturn Enter Success'", True) 
    if check_info and "Normal To DataReturn Enter Success" in check_info:
        logger.info(f'✅ normal模式切换到datareturn模式 Passed!!!')
        check_success = True 
    time.sleep(0.5)  
    # 如果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.DataReturn]
        if not check_processes(ip, expected):
            logger.error("必要进程检查失败")
            flag = False
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ Normal模式切换到DataReturn模式失败, {error_detail}')
        flag = False
    
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag
  
def datareturn_to_normal():
    """测试datareturn模式下,KL15 on触发进入normal模式"""  
    flag = True
    check_success = False 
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
    time.sleep(4)
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    check_info = ExecCommand(ip, "timeout 5s tail -f /log/mcu/message | grep -m 2 'DataReturn To Normal Enter Success'", True) 
    if check_info and "DataReturn To Normal Enter Success" in check_info:
        logger.info(f'✅ DataReturn模式切换到Normal模式 Passed!!!')
        check_success = True 
    time.sleep(0.5)
    # 果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Normal]
        if not check_processes(ip, expected):
            logger.error("必要进程检查失败")
            flag = False
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ DataReturn模式切换到Normal模式失败, {error_detail}')
        flag = False
    
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag  

def normal_to_Upgrading():
    flag = True
    check_success = False
    # time.sleep(20) 
    synctime()
    logger.info(f"KL15on,进入normal模式...")
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    timeout=5
    end_time = time.time() + timeout
    # 持续监控日志直到超时或找到匹配内容
    while time.time() < end_time and not check_success:
        check_info = ExecCommand(ip, "grep -m 1 'Normal To Upgrating Enter Success' /log/mcu/message", True) 
        if check_info and "Normal To Upgrating Enter Success" in check_info:
            logger.info(f'✅ normal模式切换到Upgrating模式 Passed!!!')
            check_success = True 
            break
        time.sleep(0.5)
    
    # 如果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Upgrading]
        if not check_processes(ip, expected):
            logger.error("Upgrading模式进程检查失败")
            flag = False
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ Normal模式切换到Upgrating模式失败, {error_detail}')
        flag = False
    return flag

def Upgrading_to_normal():
    flag = True
    check_success = False
    synctime()
    current_mode = get_current_systemmode()
    if current_mode =="Upgrading":
        logger.info(f'前置条件已满足：当前系统模式已处于{current_mode}')
            # 初始化设备
        device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
        if device_handle == 0:
            logger.error("打开周立功设备失败")
            exit(1)
    # 初始化通道（复用已有的canfd_start函数）
        chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
        test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x05, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
        logger.info(f"---Send 0x4FE:0x4FE vehicleMode=5---")
        time.sleep(5)
        test_car_wake_up.StopNM()
        test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
        logger.info(f"---Send 0x4FE:0x4FE vehicleMode !=5---")

        timeout=5
        end_time = time.time() + timeout
        # 持续监控日志直到超时或找到匹配内容
        while time.time() < end_time and not check_success:
            check_info = ExecCommand(ip, "grep -m 1 'Upgrating To Normal Enter Success' /log/mcu/message", True) 
            if check_info and "Upgrating To Normal Enter Success" in check_info:
                logger.info(f'✅ Upgrating模式切换到Normal模式 Passed!!!')
                check_success = True 
                break
            time.sleep(0.5)
        
        # 如果切换成功，检查进程
        if check_success:
            expected = MODE_PROCESS_MAP[SystemMode.Normal]
            if not check_processes(ip, expected):
                logger.error("必要进程检查失败")
                flag = False
        else:
            current_mode = get_current_systemmode()
            error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
            logger.error(f'❌ Upgrating模式切换到Normal模式 NG!!!, {error_detail}')
            flag = False
        test_car_wake_up.StopNM()
        zcanlib.ResetCAN(chn_handle)
        zcanlib.CloseDevice(device_handle)
        logger.info("准备重启系统...")
        ExecCommand(ip, "reboot", True) 
        time.sleep(30) 
        return flag
      
def datareturn_to_Sentry():
    """测试datareturn模式下,触发进入Sentry模式"""  
    flag = True 
    check_success = False
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.5) 
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(5) 
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    test_car_wake_up.SendNM(chn_handle, 0x278, [0x00, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=0.1)
    test_car_wake_up.SendNM(chn_handle, 0x2A3, [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=0.1)
    test_car_wake_up.SendNM(chn_handle, 0x2C1, [0x01, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=0.1)
    logger.info(f"---触发哨兵模式应用报文条件---")
    check_info1 = ExecCommand(ip, "timeout 5s tail -f /log/mcu/message | grep -m 1 'ModeMgr_Current_Mode:7, ModeMgr_Target_Mode:4'", True) 
    if check_info1 and "ModeMgr_Current_Mode:7, ModeMgr_Target_Mode:4" in check_info1:
            check_info2 = ExecCommand(ip, "timeout 5s tail -f /log/mcu/message | grep -m 1 'DataReturn To Sentry Enter Success'", True)
            if check_info2:
                logger.info(f'✅ datareturn模式切换到Sentry模式 Passed!!!')
                check_success = True
    else:
        logger.error(f'❌ MCU未触发sentry模式切换请求')
        flag = False
    time.sleep(0.5)
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Sentry]
        if not check_processes(ip, expected):
            logger.error("Sentry模式进程检查失败")
            flag = False
    else:
        current_mode = get_current_systemmode()
        error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
        logger.error(f'❌ datareturn模式切换到Sentry模式 NG!!!, {error_detail}')
        flag = False

    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def normal_to_Sentry():
    """测试normal模式下,触发进入Sentry模式"""  
    flag = True 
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
    check_info = ExecCommand(ip, "timeout 5s stdbuf -oL tail -f /log/mcu/message | grep -m 1 'Normal To Sentry Enter Success'", True) 
    if check_info and "Normal To Sentry Enter Success" in check_info:
        logger.info(f'✅ Normal模式切换到Sentry模式 Passed!!!')
        check_success = True 
    time.sleep(0.5)
       
    # 如果切换成功，检查进程
    if check_success:
        expected = MODE_PROCESS_MAP[SystemMode.Sentry]
        if not check_processes(ip, expected):
            logger.error("Sentry模式进程检查失败")
            flag = False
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
    time.sleep(30)
    return flag
 
def Sentry_to_normal():  
    flag = True 
    check_success = False
    time.sleep(20) 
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
    time.sleep(5) 
    current_mode = get_current_systemmode()
    if current_mode =="Sentry":
        logger.info(f'前置条件已满足：当前系统模式已处于{current_mode}')
        new_data = [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]  # 修改第三个字节为0x04
        test_car_wake_up.SendNM(chn_handle,0x278,new_data)
        check_info = ExecCommand(ip, "timeout 5s stdbuf -oL tail -f /log/mcu/message | grep -m 1 'Sentry To Normal Enter Success' ", True) 
        if check_info and "Sentry To Normal Enter Success" in check_info:
            logger.info(f'✅ Sentry模式切换到Normal模式 Passed!!!')
            check_success = True 
        time.sleep(0.5)
        if check_success:
            expected = MODE_PROCESS_MAP[SystemMode.Normal]
            if not check_processes(ip, expected):
                logger.error("Normal模式进程检查失败")
                flag = False
        else:
            current_mode = get_current_systemmode()
            error_detail = f"6秒内未检测到模式切换成功信号，当前模式: {current_mode}"
            logger.error(f'❌ Sentry模式切换到Normal模式 NG!!!, {error_detail}')
            flag = False

    else:
        logger.error(f'前置条件不满足：当前系统模式处于{current_mode}，未处于Sentry模式')
        flag = False
    
    test_car_wake_up.StopNM()
    # zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag
  
def datareturn_to_presleep(mcu_serial_log):
    """测试datareturn模式下,KL15 OFF触发进入presleep模式"""
    flag = False
    time_flag = False
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.5) 
    try:
        synctime()
        relay = RelayController(port)
        relay.open_relay(1)
        logger.info("---KL15 off---")
        start_time_global = time.time()
        phase_start_time = None
        if not os.path.exists(mcu_serial_log):
            logger.error(f"错误：日志文件 '{mcu_serial_log}' 不存在")
            return False

        with open(mcu_serial_log, 'r', encoding='utf-8', errors='ignore') as file:
            file.seek(0, os.SEEK_END)
            last_position = file.tell()

            while time.time() - start_time_global < 15:
                # 检查文件更新
                current_position = file.tell()
                file.seek(0, os.SEEK_END)
                new_position = file.tell()
                
                if new_position > current_position:
                    file.seek(last_position)
                    new_content = file.read(new_position - last_position)
                    last_position = new_position

                    # 第一阶段：检测进入DataReturn模式
                    if not phase_start_time:
                        if "ModeMgr_Current_Mode:7, ModeMgr_Target_Mode:1" in new_content:
                            phase_start_time = time.time()
                            logger.info("✅ 当前系统模式为DataReturn模式,k开始切换至Presleep模式")
                    
                    # 第二阶段：检测进入Presleep模式
                    if phase_start_time and "DataReturn To Presleep Enter Success" in new_content:
                        phase_end_time = time.time()
                        time_interval = phase_end_time - phase_start_time
                        
                        if 0 <= time_interval <= 10:
                            time_flag = True
                            logger.info(f"✅ 时间间隔符合要求: {time_interval:.2f}s")
                        else:
                            logger.warning(f"⚠️ 时间间隔超出范围: {time_interval:.2f}s")                       
                        flag = True
                        break
                time.sleep(0.05)
    except Exception as e:
        logger.error(f"读取日志时出错: {str(e)}")
    finally:
        relay.close_relay(1)
        logger.info("---KL15 on,恢复正常供电---")
        time.sleep(30)
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    # 结果判定
    if flag:
        if time_flag:
            logger.info('✅ DataReturn To Presleep 测试通过!')
        else:
            logger.error('❌ DataReturn To Presleep 时间验证失败!')
    else:
        logger.error('❌ DataReturn To Presleep 未检测到状态转换!')
    return flag and time_flag

def datareturn_to_Factory(mcu_serial_log):
    """测试KL15关闭触发DataReturn模式"""  
    flag = True 
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.5) 
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(4) 
    phase_start_time = time.time()
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    logger.info(f"---Send 0x4FE:0x4FE vehicleMode=2---")

    start_time = time.time()
    if not os.path.exists(mcu_serial_log):
        logger.error(f"错误：日志文件 '{mcu_serial_log}' 不存在")
        return False
    try:
        with open(mcu_serial_log, 'r', encoding='utf-8', errors='ignore') as file:
            # 定位到文件末尾
            file.seek(0, os.SEEK_END)
            last_position = file.tell()

            while time.time() - start_time < 15:
                current_position = file.tell()
                file.seek(0, os.SEEK_END)
                end_position = file.tell()
                if end_position > current_position:
                    # 回到上次读取位置并获取新内容
                    file.seek(last_position)
                    new_content = file.read(end_position - last_position)
                    last_position = end_position
                    target_string="DataReturn To Factory Enter Success"

                    # 检查目标字符串
                    if  phase_start_time and target_string in new_content:
                        phase_end_time = time.time()
                        time_interval = phase_end_time - phase_start_time
                        
                        if 0 <= time_interval <= 10:
                            time_flag = True
                            logger.info(f"✅ DataReturn To Factory时间间隔符合要求: {time_interval:.2f}s")
                        else:
                            logger.warning(f"⚠️ DataReturn To Factory时间间隔超出范围: {time_interval:.2f}s")

                        logger.info(f'✅ DataReturn To Factory Enter Success Passed!!!')
                        flag = True
                        break

                    else:
                    # 没有新内容时短暂休眠
                        time.sleep(0.1)
                        flag = False

    except Exception as e:
        logger.error(f"读取日志时出错: {str(e)}")
        flag = False
    if not flag:
        logger.error(f'❌ DataReturn To Factory Enter Success NG!!!')
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    logger.info("准备重启系统...")
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag 

def Normal_to_Factory(mcu_serial_log):
    flag = True 
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0) 
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    logger.info(f"---Send 0x4FE:0x4FE vehicleMode=2---")
    start_time = time.time()
    if not os.path.exists(mcu_serial_log):
        logger.error(f"错误：日志文件 '{mcu_serial_log}' 不存在")
        return False
    try:
        with open(mcu_serial_log, 'r', encoding='utf-8', errors='ignore') as file:
            # 定位到文件末尾
            file.seek(0, os.SEEK_END)
            last_position = file.tell()

            while time.time() - start_time < 15:
                current_position = file.tell()
                file.seek(0, os.SEEK_END)
                end_position = file.tell()
                if end_position > current_position:
                    # 回到上次读取位置并获取新内容
                    file.seek(last_position)
                    new_content = file.read(end_position - last_position)
                    last_position = end_position
                    target_string="Normal To Factory Enter Success"

                    # 检查目标字符串
                    if  target_string in new_content:
                        end_time = time.time()
                        time_interval = end_time - start_time
                        if 0 <= time_interval <= 10:
                            logger.info(f"✅ Normal To Factory时间间隔符合要求: {time_interval:.2f}s")
                        else:
                            logger.warning(f"⚠️ Normal To Factory时间间隔超出范围: {time_interval:.2f}s")

                        logger.info(f'✅ Normal To Factory Enter Success Passed!!!')
                        flag = True
                        break
                    else:
                    # 没有新内容时短暂休眠
                        time.sleep(0.1)
                        flag = False
    except Exception as e:
        logger.error(f"读取日志时出错: {str(e)}")
        flag = False
    if not flag:
        logger.error(f'❌ Normal To Factory Enter Success NG!!!')
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    return flag
   
def Factory_to_Normal(mcu_serial_log):
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    chn_handle = canfd_start(zcanlib, device_handle, 0) 
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    time.sleep(10) 
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    start_time = time.time()
    if not os.path.exists(mcu_serial_log):
        logger.error(f"错误：日志文件 '{mcu_serial_log}' 不存在")
        return False
    try:
        with open(mcu_serial_log, 'r', encoding='utf-8', errors='ignore') as file:
            # 定位到文件末尾
            file.seek(0, os.SEEK_END)
            last_position = file.tell()

            while time.time() - start_time < 20:
                current_position = file.tell()
                file.seek(0, os.SEEK_END)
                end_position = file.tell()
                if end_position > current_position:
                    # 回到上次读取位置并获取新内容
                    file.seek(last_position)
                    new_content = file.read(end_position - last_position)
                    last_position = end_position
                    target_string="Factory To Normal Enter Success"

                    # 检查目标字符串
                    if  target_string in new_content:
                        end_time = time.time()
                        time_interval = end_time - start_time
                        if 0 <= time_interval <= 10:
                            logger.info(f"✅ Factory To Normal时间间隔符合要求: {time_interval:.2f}s")
                        else:
                            logger.warning(f"⚠️ Factory To Normal时间间隔超出范围: {time_interval:.2f}s")

                        logger.info(f'✅ Factory To Normal Enter Success Passed!!!')
                        flag = True
                        break
                    else:
                    # 没有新内容时短暂休眠
                        time.sleep(0.1)
                        flag = False
    except Exception as e:
        logger.error(f"读取日志时出错: {str(e)}")
        flag = False

    if not flag:
        logger.error(f'❌ Factory To Normal Enter Success NG!!!')
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    return flag
   
def 复位_to_presleep(mcu_serial_log):
    """测试KL15关闭触发DataReturn模式"""  
    flag = True
    ps = None
    time.sleep(20) 
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x774, [0x02, 0x11, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00])
    logger.info(f"---Send 11 01复位---")
    start_time = time.time()
    if not os.path.exists(mcu_serial_log):
        logger.error(f"错误：日志文件 '{mcu_serial_log}' 不存在")
        return False
    try:
        with open(mcu_serial_log, 'r', encoding='utf-8', errors='ignore') as file:
            # 定位到文件末尾
            file.seek(0, os.SEEK_END)
            last_position = file.tell()

            while time.time() - start_time < 20:
                current_position = file.tell()
                file.seek(0, os.SEEK_END)
                end_position = file.tell()
                if end_position > current_position:
                    # 回到上次读取位置并获取新内容
                    file.seek(last_position)
                    new_content = file.read(end_position - last_position)
                    last_position = end_position
                    target_string="Normal To Presleep Enter Success"

                    # 检查目标字符串
                    if  target_string in new_content:
                        end_time = time.time()
                        time_interval = end_time - start_time
                        if 0 <= time_interval <= 10:
                            logger.info(f"✅ Normal To Presleep时间间隔符合要求: {time_interval:.2f}s")
                        else:
                            logger.warning(f"⚠️ 1101复位 To Presleep时间间隔超出范围: {time_interval:.2f}s")

                        logger.info(f'✅ 1101复位 To Presleep Enter Success Passed!!!')
                        flag = True
                        break
                    else:
                    # 没有新内容时短暂休眠
                        time.sleep(0.1)
                        flag = False
    except Exception as e:
        logger.error(f"读取日志时出错: {str(e)}")
        flag = False
    if not flag:
        logger.error(f'❌ 1101复位 To Presleep Enter Success NG!!!')
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    time.sleep(30) 
    return flag
       
def test_h56d_modechange_test():
    case_result = True
    logger.info(f'---------------台架模式切换管理压测---------------')
    seriallogger = SerialLogger()
    current_date = datetime.now().strftime("%Y-%m-%d")
    current_time = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
    mcu_serial_log = os.path.join(args['test_version_data'], f'{current_time}_mcu_serial.log')
    seriallogger.open_com_record(serial_com, mcu_serial_log)

    # 主测试循环
    for reset_time in range(reset_times):
        logger.info(f'========测试循环:({reset_time+1}/{reset_times})========')
        check_items = [
        # normal_to_datareturn(),
        # datareturn_to_normal(),
        normal_to_Upgrading(),
        Upgrading_to_normal(),
        datareturn_to_Sentry(),
        # normal_to_Sentry(),
        # Sentry_to_normal(),
        # Normal_to_Calibration(),
        # Calibration_to_Normal(mcu_serial_log),
        # datareturn_to_Factory(mcu_serial_log),
        datareturn_to_presleep(mcu_serial_log),
        # Normal_to_Factory(mcu_serial_log),
        # Factory_to_Normal(mcu_serial_log),
        # 复位_to_presleep(mcu_serial_log),
        ]

        if not all(check_items):
            case_result = False
            current_time = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
            time.sleep(30) 
            download_app_log(ip, f'modechange_{current_time}_{reset_time}')
            SshShell(ip, ['rm -rf /log/*'])
            ExecCommand(ip, "reboot", True) 
            time.sleep(30) 
        # SshShell(ip, ['rm -rf /log/*'])
        ExecCommand(ip, "reboot", True) 
        time.sleep(30)   
    seriallogger.close_com_record(serial_com)
    return case_result







    










    
   



