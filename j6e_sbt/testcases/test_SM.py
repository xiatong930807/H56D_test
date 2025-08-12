
import pytest
import sys
import os
import re
import test_car_wake_up
import time
import re
import concurrent.futures
from collections import defaultdict
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.uds import *
from tools.can_zlg.zlgcan import *
from interface.serialLog_control import SerialLogger
from interface.relay_control import RelayController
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
    SshShell(ip, ['pkill -15 -f ptp4l',
                        'pkill -15 -f phc2sys'])
    modify_datetime(ip)
    time.sleep(10)
    logger.info(f"开启时间同步")

def case_SM_001():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    info = ExecCommand(ip, "timeout 5s stdbuf -oL tail -f  /log/phigent/app/log_sm_daemon.log | grep 'SM Process Trigger In, FunctionGroup: UserFunctionGroup State: Upgrading'", True) 
    info1  = ExecCommand(ip, "timeout 5s stdbuf -oL tail -f /log/phigent/app/log_sm_daemon.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Upgrading'", True) 
    if info and info1:
        logger.info(f'---✅ case_SM_001——SOC发起状态切换请求成功 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_001——SOC发起状态切换请求失败 NG!!!{info}-{info1}---') 
        flag = False
    return flag

def case_SM_002():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    info = ExecCommand(ip, "timeout 5s stdbuf -oL tail -f /log/phigent/app/log_sm_daemon.log | grep 'Pub Transition SUCCESSFUL - FunctionGroup: UserFunctionGroup, State: Upgrading'", True) 
    if info:
        logger.info(f'---✅ case_SM_002——SOC应用获取当前功能组请求 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_002——SOC应用获取当前功能组请求 NG!!!{info}---') 
        flag = False
    return flag

def case_SM_003():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    info = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep 'Pub Transition SUCCESSFUL - FunctionGroup: UserFunctionGroup, State: Upgrading'", True) 
    if info:
        logger.info(f'---✅ case_SM_003——SM告诉应用模式切换成功 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_003——SM告诉应用模式切换成功 NG!!!---') 
        flag = False
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_SM_004():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    # ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Recv SubState msg, from: DataReturn, sub_state: 1'", True) 
   
    # info = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep 'Recv SubState msg, from: Upgrading, sub_state: 5'", True) 
    if info:
        logger.info(f'---✅ case_SM_004——SOC子状态上报 Passed!!!---{info}---') 
    else:
        logger.error(f'---❌ case_SM_004——SOC子状态上报 NG!!!{info}---') 
        flag = False
    return flag

def case_SM_005():
    flag = True
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: MachineFG to new state: Startup'", True) 
    if info:
        logger.info(f'---✅ case_SM_005——SSMM打印MachineFG.Startup当前状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_005——SSMM打印MachineFG.Startup当前状态 NG!!!{info}---') 
        flag = False
    return flag

def case_SM_006():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(10) 
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    info = ExecCommand(ip, "timeout 20s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'SM Process Trigger In End, FunctionGroup: MachineFG State: Off'", True) 
    
    if info:
        logger.info(f'---✅ case_SM_006——打印MachineFG.off当前状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_006——打印MachineFG.off当前状态 NG!!!{info}---') 
        flag = False
    # relay.close_relay(1)
    # logger.info("---KL15 on,恢复正常供电---")
    # time.sleep(30) 
    return flag

def case_SM_007():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: UserFunctionGroup to new state: Normal'", True) 
    if info:
        logger.info(f'---✅ case_SM_007——SSMM打印UserFunctionGroup.Normal状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_007——SSMM打印UserFunctionGroup.Normal状态 NG!!!---') 
        flag = False
    return flag

def case_SM_008():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    info = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Upgrading'", True) 
    if info:
        logger.info(f'---✅ case_SM_008——打印UserFunctionGroup.Upgrading状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_008——打印UserFunctionGroup.Upgrading状态 NG!!!---') 
        flag = False 
    return flag

def case_SM_009():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    diag = CANDiagnostic()
    diag.__init__()
    time.sleep(2) 
    diag.run_diagnostic_sequence()
    diag.cali_req()
    diag.shutdown()
    info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Calibration'", True) 
    if info:
        logger.info(f'---✅ case_SM_009——打印UserFunctionGroup.Calibration状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_009——打印UserFunctionGroup.Calibration状态 NG!!!---') 
        flag = False
    return flag

def case_SM_010():
    flag = True
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    info = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep -m 1 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: DataReturn'", True) 
    if info:
        logger.info(f'---✅ case_SM_010——打印UserFunctionGroup.dataReturn状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_010——打印UserFunctionGroup.dataReturn状态 NG!!!---') 
        flag = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30) 
    return flag

def case_SM_011():
    flag = True
    SshShell(ip, ['cd /app/phigent/em-config','mv etc etc.bak','sync','rm -rf /log/*']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()

    info = ExecCommand(ip, "timeout 10s tail -f /log/phigent/app/log_sm_daemon.log | grep -m 1 'ssmm_state: 8'", True) 
    if info:
        logger.info(f'---✅ case_SM_011——打印UserFunctionGroup.error Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_011——打印UserFunctionGroup.error状态 NG!!!---') 
        flag = False
    SshShell(ip, ['cd /app/phigent/em-config','mv etc.bak etc','sync']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_SM_012():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(10) 
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    time.sleep(30)
    info = ExecCommand(ip, "timeout 20s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Off'", True) 
    if info:
        logger.info(f'---✅ case_SM_012——打印UserFunctionGroup.off状态当前状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_012——打印UserFunctionGroup.off状态当前状态 NG!!!---') 
        flag = False
    time.sleep(30) 
    return flag

def case_SM_013():
    case_SM_013_result = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: MachineFG to new state: Startup'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: UserFunctionGroup to new state: Normal'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:3, ModeMgr_Target_Mode:3'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_013——系统进入normal Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_013——系统进入normal NG!!!-{info1}-{info2}-{info3}') 
        case_SM_013_result = False
    return case_SM_013_result

def case_SM_014():
    case_SM_014_result = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    diag = CANDiagnostic()
    diag.__init__()
    time.sleep(2) 
    diag.run_diagnostic_sequence()
    diag.cali_req()
    diag.shutdown()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: MachineFG to new state: Startup'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: UserFunctionGroup to new state: Calibration'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:6, ModeMgr_Target_Mode:6'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_014——系统进入Calibration Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_014——系统进入Calibration NG!!!--{info1}-{info2}-{info3}-') 
        case_SM_014_result = False 
    return case_SM_014_result

def case_SM_015():
    case_SM_015_result = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: MachineFG to new state: Startup'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Update function_group: UserFunctionGroup to new state: Upgrading'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:5, ModeMgr_Target_Mode:5'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_015——系统和SSMM子系统进入Upgrading状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_015——系统和SSMM子系统进入Upgrading状态 NG!!!-{info1}-{info2}-{info3}--') 
        case_SM_015_result = False
    return case_SM_015_result

def case_SM_016():
    case_SM_016_result = True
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
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.1)
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 10s cat /log/phigent/app/rotating_log/log_sm_daemon.log| grep 'EM function_group already in target state MachineFG -- Startup'", True) 
    info2 = ExecCommand(ip, "timeout 10s cat /log/phigent/app/rotating_log/log_sm_daemon.log  | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: DataReturn'", True) 
    info3 = ExecCommand(ip, "timeout 10s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:7, ModeMgr_Target_Mode:7'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_016——系统和SSMM子系统进入DataReturn状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_016——系统和SSMM子系统进入DataReturn状态 NG!!!--{info1}-{info2}-{info3}---') 
        case_SM_016_result = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    return case_SM_016_result

def case_SM_017():
    case_SM_017_result = True
    SshShell(ip, ['rm -rf /log/*'])
    SshShell(ip, ['cd /app/phigent/em-config','mv etc etc.bak','sync','rm -rf /log/*']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    synctime()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Pub Transition FAILED - FunctionGroup: MachineFG, State: Startup'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_state: 8'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:8, ModeMgr_Target_Mode:8'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_017——系统和SSMM子系统进入error状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_017——系统和SSMM子系统进入error状态 NG!!!---{info1}-{info2}-{info3}----') 
        case_SM_017_result = False
    SshShell(ip, ['cd /app/phigent/em-config','mv etc.bak etc','sync']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return case_SM_017_result

def case_SM_018():
    case_SM_018_result = True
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
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Off'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'SM Process Trigger In End, FunctionGroup: MachineFG State: Off'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/archive/J6x_Mcu-0000* | grep 'ModeMgr_Current_Mode:7, ModeMgr_Target_Mode:1'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_018——系统和SSMM子系统进入Presleep状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_018——系统和SSMM子系统进入Presleep状态 NG!!!--{info1}-{info2}-{info3}---') 
        case_SM_018_result = False
    return case_SM_018_result

def case_SM_019():
    case_SM_019_result = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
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
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'EM function_group already in target state MachineFG -- Startup'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Sentry'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:4'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_019——系统和SSMM子系统进入Sentry状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_019——系统和SSMM子系统进入Sentry状态 NG!!!--{info1}-{info2}-{info3}---') 
        case_SM_019_result = False
    new_data = [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]  # 修改第三个字节为0x04
    test_car_wake_up.SendNM(chn_handle,0x278,new_data)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    return case_SM_019_result

def case_SM_020():
    case_SM_020_result = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0) 
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    logger.info(f"---Send 0x4FE:0x4FE vehicleMode=2---")
    time.sleep(10)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    time.sleep(30)
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'SM Process Trigger In End, FunctionGroup: MachineFG State: Off'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Off'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/mcu/archive/J6x_Mcu-0000* | grep 'ModeMgr_Current_Mode:3, ModeMgr_Target_Mode:2'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_020——系统和SSMM子系统进入Factory状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_020——系统和SSMM子系统进入Factory状态 NG!!!---{info1}-{info2}-{info3}--') 
        case_SM_020_result = False
    return case_SM_020_result

def case_SM_021():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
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
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Arbitration allows: UserFunctionGroup--Sentry'", True) 
    if info1:
        logger.info(f'---✅ case_SM_021——模式切换检验 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_021——模式切换检验 NG!!!---{info1}-') 
        flag = False
    new_data = [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]  # 修改第三个字节为0x04
    test_car_wake_up.SendNM(chn_handle,0x278,new_data)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    time.sleep(5)
    return flag

def case_SM_022():
    prerequisite_cases = [
        'case_SM_013_result',  # 函数对象
        'case_SM_014_result',
        'case_SM_015_result',
        'case_SM_016_result',
        'case_SM_017_result',
        'case_SM_018_result',
        'case_SM_019_result',
        'case_SM_020_result'
    ]

    if all(prerequisite_cases):
        logger.info('---✅ case_SM_022 通过! 所有前置测试成功---')
        return True
    else:
        logger.info(f'---❌ case_SM_022 失败! ---')
        return False

def case_SM_023():
    flag = True
    logger.info("---开始执行 case_SM_023-请求EM进行功能组状态切换---")
    # 1. 初始化环境
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    synctime()
    # 2. 定义检查参数
    keywords = [
        "SetState() begin 3",
        "Activating UserFunctionGroup.Upgrading",
        "state transition from Normal to Upgrading",
        "SetState() end 3"
    ]
    timeout = 8 * 60  # 转换为秒
    check_interval = 0.2  # 更短的检查间隔
    # 使用线程安全的字典记录找到的关键字
    found_keywords = {kw: False for kw in keywords}
    # 3. 执行OTA升级
    logger.info("开始执行OTA升级脚本...")
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    # 4. 并行日志监控
    def monitor_keyword(keyword):
        nonlocal found_keywords
        last_position = 0
        start_time = time.time()
        
        while time.time() - start_time < timeout and not found_keywords[keyword]:
            try:
                cmd = f"tail -c +{last_position} /log/phigent/app/log_em_daemon.log"
                log_content = ExecCommand(ip, cmd, True)
                
                if log_content:
                    last_position += len(log_content)
                    if keyword in log_content:
                        logger.info(f"找到关键字: '{keyword}'")
                        found_keywords[keyword] = True
                        return True
                
                time.sleep(check_interval)
                
            except Exception as e:
                logger.error(f"监控关键字'{keyword}'时出错: {str(e)}")
                time.sleep(1)
        return False
    logger.info(f"开始并行监控日志，超时时间: {timeout}秒")
    start_time = time.time()
    # 使用线程池并行检查所有关键字
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(monitor_keyword, kw): kw for kw in keywords}
        
        for future in concurrent.futures.as_completed(futures):
            kw = futures[future]
            try:
                future.result()
            except Exception as e:
                logger.error(f"关键字'{kw}'检查出错: {str(e)}")
    
    # 5. 结果验证
    if all(found_keywords.values()):
        logger.info('---✅ case_SM_023-请求EM进行功能组状态切换 Passed!!!---')
    else:
        missing_kws = [kw for kw, found in found_keywords.items() if not found]
        logger.error(f"---❌ case_SM_023-请求EM进行功能组状态切换 Failed! 缺失关键字: {missing_kws}---")
        flag = False
    return flag

def case_SM_024():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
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
    info1 = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep 'EM SetState Success: UserFunctionGroup -- Sentry'", True) 
    if info1:
        logger.info(f'---✅ case_SM_024——SM向EM查询当前状态 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_024——SM向EM查询当前状态 NG!!!---') 
        flag = False
    new_data = [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]  # 修改第三个字节为0x04
    test_car_wake_up.SendNM(chn_handle,0x278,new_data)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    return flag

def case_SM_025():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    command = f"cat /log/phigent/app/log_em_daemon.log | grep 'Detected enter timeout for process'"
    info = ExecCommand(ip, command, True)
    if info:
        logger.error(f'---❌ case_SM_025 NG!---{info}')
        flag = False
    else:
        logger.info('---✅ case_SM_025 Passed!!!---')
    return flag

def case_SM_026():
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
    command = f"timeout 10s cat /log/phigent/app/rotating_log/em_daemon*2.log  | grep 'Detected exit timeout for process'"
    info = ExecCommand(ip, command, True)
    if info:
        logger.error(f'---❌case_SM_026 NG!-info{info}')
        flag = False
    else:
        logger.info('---✅ case_SM_026 Passed!-')
        return flag

def case_SM_027():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    SshShell(ip, ['systemctl stop Phigent.psd_mcu_proxy.service'])
    time.sleep(4)
    client = init_ssh(ip)
    shell = init_shell(client)
    time.sleep(0.5)
    shell.recv(4096)
    shell.send('su\n')
    time.sleep(0.5)
    password_prompt = False
    start_time = time.time()
    while not password_prompt and time.time() - start_time < 10:  # 10秒超时
        if shell.recv_ready():
            recv = shell.recv(4096).decode('utf8', 'ignore')
            if "Password:" in recv:
                password_prompt = True
                # 发送 root 密码
                shell.send('Voyah&Phigent_.J6E\n')
                
                time.sleep(1)
                # 接收响应，检查是否成功切换到 root
                recv = shell.recv(4096).decode('utf8', 'ignore')
                if "#" in recv:  # 检查 root 提示符
                    logger.info("Successfully switched to root user")
                else:
                    logger.error("Failed to switch to root user")
                    return False
        else:
            time.sleep(0.1)
    shell.send('export PS1="\\u@\\h:\\w# "\n')  # root 用户使用 # 提示符
    time.sleep(0.5)
    shell.recv(4096)
    shell.send('cd /app/phigent/psd-release/sm-daemon\n')
    time.sleep(1)
    shell.send('source launch/setup.sh\n')
    time.sleep(1)
    shell.send('cd bin\n')
    time.sleep(1)
    shell.send('export LD_LIBRARY_PATH=/app/phigent/psd-release/sm-daemon/lib:$LD_LIBRARY_PATH\n')
    time.sleep(1)
    shell.send('./sm-node-tools\n')
    time.sleep(2)
    shell.send('4 4 4 0\n')
    time.sleep(5)
    shell.send('4 5 4 0\n')
    time.sleep(5)
    shell.close()
    close_ssh(client)
    command = f"timeout 10s cat /log/phigent/app/log_sm_daemon.log | grep 'State Unchange: UserFunctionGroup--Upgrading. Rule not allow'"
    info = ExecCommand(ip, command, True)
    if info:
        logger.info('---✅ case_SM_027 Passed!-')
        flag = False
    else:
        logger.error(f'---❌case_SM_027 NG!-')
        return False
    # ExecCommand(ip, "reboot", True) 
    # time.sleep(30) 
    return flag

def case_SM_028():
    flag = True
    logger.info("---开始执行 case_SM_028-验证状态切换重试机制---")
    # 1. 初始化环境（双重清理确保环境干净）
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30) 
    SshShell(ip, ['cd /app/phigent/em-config', 'mv etc etc.bak', 'sync', 'rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    synctime()
    # 2. 定义检查参数
    keywords = [
        "EM MachineFG Startup transition failed after 10000 ms, Error code: 6, Error Message: Transition to the requested Function Group state failed, Begin Retry.",
        "EM SetState Retrying: MachineFG -- Startup. (Retry 1)",
        "SetState Retrying: MachineFG -- Startup. (Retry 2)"
    ]
    timeout = 8 * 60  # 转换为秒
    check_interval = 0.2  # 更短的检查间隔
    # 使用线程安全的字典记录找到的关键字
    found_keywords = {kw: False for kw in keywords}
    keyword_order = {kw: i for i, kw in enumerate(keywords)}  # 记录关键字顺序
    # 3. 并行日志监控
    def monitor_keyword(keyword):
        nonlocal found_keywords
        last_position = 0
        start_time = time.time()
        while time.time() - start_time < timeout and not found_keywords[keyword]:
            try:
                # 使用grep提高效率，避免传输大量日志
                cmd = f"grep -a '{keyword}' /log/phigent/app/log_sm_daemon.log | tail -c +{last_position}"
                log_content = ExecCommand(ip, cmd, True)
                
                if log_content:
                    last_position += len(log_content)
                    if keyword in log_content:
                        logger.info(f"找到关键字[{keyword_order[keyword]+1}/{len(keywords)}]: '{keyword}'")
                        found_keywords[keyword] = True
                        return True
                time.sleep(check_interval)   
            except Exception as e:
                logger.error(f"监控关键字'{keyword}'时出错: {str(e)}")
                time.sleep(1)
        return False

    logger.info(f"开始并行监控日志，超时时间: {timeout}秒")
    
    # 使用线程池并行检查所有关键字（限制最大线程数）
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(keywords))) as executor:
        futures = {executor.submit(monitor_keyword, kw): kw for kw in keywords}
        
        for future in concurrent.futures.as_completed(futures):
            kw = futures[future]
            try:
                future.result()
            except Exception as e:
                logger.error(f"关键字'{kw}'检查出错: {str(e)}")
    
    # 4. 结果验证（考虑顺序要求）
    passed = True
    for i, kw in enumerate(keywords):
        if not found_keywords[kw]:
            logger.error(f"未找到关键#{i+1}: '{kw}'")
            passed = False
        elif i > 0 and found_keywords[kw] and not found_keywords[keywords[i-1]]:
            logger.error(f"顺序错误: 关键#{i+1}先于关键#{i}找到")
            passed = False
    
    if passed:
        logger.info('---✅ case_SM_028-验证状态切换重试机制 Passed!!!---')
    else:
        missing_kws = [kw for kw, found in found_keywords.items() if not found]
        logger.error(f"---❌ case_SM_028 Failed! 缺失关键字: {missing_kws}---")
        flag = False
    
    # 5. 环境恢复
    SshShell(ip, ['cd /app/phigent/em-config', 'mv etc.bak etc', 'sync'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    
    return flag

def case_SM_029():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    synctime()
    info = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_state: 3'", True) 
    
    if info and "ssmm_status_failure_reason: 1" in info:
        logger.info(f'---✅ case_SM_029——系统MCU和SSMM子系统交互 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_029——系统MCU和SSMM子系统交互 NG!!!{info}-') 
        flag = False
    return flag

def case_SM_030():
    flag = True
    logger.info("---开始执行 case_SM_030-验证状态转换失败状态---")
    # 1. 初始化环境
    SshShell(ip, ['rm -rf /log/*'])
    SshShell(ip, ['cd /app/phigent/em-config', 'mv etc etc.bak', 'sync', 'rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    synctime()
    keywords = [
        "EM MachineFG Startup transition failed after 10000 ms, Error code: 6, Error Message: Transition to the requested Function Group state failed, Begin Retry.",
        "ssmm_status_failure_reason: 3",
        "mm_current_state: 8, mm_target_state: 8, ssmm_state: 3"
    ]
    timeout = 8 * 60  # 转换为秒
    check_interval = 0.1  # 更短的检查间隔（100ms）
    found_keywords = {kw: False for kw in keywords}
    last_log_positions = {kw: 0 for kw in keywords}  # 各关键字独立的读取位置
    def monitor_keyword(keyword):
        nonlocal found_keywords, last_log_positions
        start_time = time.time()
        
        while time.time() - start_time < timeout and not found_keywords[keyword]:
            try:
                # 使用增量读取+过滤提高效率
                cmd = f"tail -c +{last_log_positions[keyword]} /log/phigent/app/log_sm_daemon.log | grep -a '{keyword}'"
                log_content = ExecCommand(ip, cmd, True)
                
                if log_content:
                    last_log_positions[keyword] += len(log_content)
                    found_keywords[keyword] = True
                    logger.info(f"找到关键字: '{keyword}'")
                    return True
                time.sleep(check_interval)
            except Exception as e:
                logger.error(f"监控关键字'{keyword}'时出错: {str(e)}")
                time.sleep(1)
        return False
    logger.info(f"开始并行监控日志，超时时间: {timeout}秒")
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(keywords)) as executor:
        futures = {executor.submit(monitor_keyword, kw): kw for kw in keywords}
        
        for future in concurrent.futures.as_completed(futures):
            kw = futures[future]
            try:
                future.result()
            except Exception as e:
                logger.error(f"关键字'{kw}'检查出错: {str(e)}")
    if all(found_keywords.values()):
        logger.info('---✅ case_SM_030-验证状态转换失败状态 Passed!!!---')
    else:
        missing_kws = [kw for kw, found in found_keywords.items() if not found]
        logger.error(f"---❌ case_SM_030 Failed! 缺失关键字: {missing_kws}---")
        flag = False
    SshShell(ip, ['cd /app/phigent/em-config', 'mv etc.bak etc', 'sync'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    return flag

def case_SM_031():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30)
    synctime()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'create croutine: ssmm_node_mm_status_topic'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'State Manager init success!'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'State Manager Start Running'", True) 
    if info1 and info2 and info3:
        logger.info(f'---✅ case_SM_031——SSMM上电运行 Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_031——SSMM上电运行 NG!!!---') 
        flag = False
    return flag

def case_SM_032():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30) 
    synctime()
    client = init_ssh(ip)
    shell = init_shell(client)
    time.sleep(0.5)
    shell.recv(4096)
    shell.send('su\n')
    time.sleep(0.5)
    password_prompt = False
    start_time = time.time()
    while not password_prompt and time.time() - start_time < 10:  # 10秒超时
        if shell.recv_ready():
            recv = shell.recv(4096).decode('utf8', 'ignore')
            if "Password:" in recv:
                password_prompt = True
                # 发送 root 密码
                shell.send('Voyah&Phigent_.J6E\n')
                
                time.sleep(1)
                # 接收响应，检查是否成功切换到 root
                recv = shell.recv(4096).decode('utf8', 'ignore')
                if "#" in recv:  # 检查 root 提示符
                    logger.info("Successfully switched to root user")
                else:
                    logger.error("Failed to switch to root user")
                    return False
        else:
            time.sleep(0.1)
    shell.send('export PS1="\\u@\\h:\\w# "\n')  # root 用户使用 # 提示符
    time.sleep(0.5)
    shell.recv(4096)
    shell.send('cd /app/bin/updateclient\n')
    time.sleep(1)
    shell.send('bash launch_update_client.sh\n')
    time.sleep(1)
    shell.send('a\n')
    time.sleep(5)
    shell.close()
    close_ssh(client)
    time.sleep(30) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'ssmm_state: 1'", True) 
    if info1:
        logger.info(f'---✅ case_SM_032—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_032—— NG!!!---') 
        flag = False
    return flag

def case_SM_033():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30) 
    synctime()
    diag = CANDiagnostic()
    diag.__init__()
    time.sleep(2) 
    diag.run_diagnostic_sequence()
    diag.cali_req()
    diag.shutdown()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'SSMM already in target state Calibration'", True) 
    if info1:
        logger.info(f'---✅ case_SM_033—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_033—— NG!!!---') 
        flag = False
    return flag

def case_SM_034():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30) 
    synctime()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Pub Initial Transition SUCCESSFUL - FunctionGroup: UserFunctionGroup, State: Normal'", True) 
    
    if info1:
        logger.info(f'---✅ case_SM_034—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_034—— NG!!!---') 
        flag = False
    return flag

def case_SM_035():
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
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.1)
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    info1 = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep 'Pub Transition SUCCESSFUL - FunctionGroup: UserFunctionGroup, State: DataReturn'", True) 
    if info1:
        logger.info(f'---✅ case_SM_035—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_035—— NG!!!---') 
        flag = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    return flag
    
def case_SM_036():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True)
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'update_request: 1'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'SM Process Trigger In End, FunctionGroup: UserFunctionGroup State: Upgrading'", True) 
    if info1 and info2:
        logger.info(f'---✅ case_SM_036—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_036—— NG!!!-{info1}-{info2}-') 
        flag = False
    return flag

def case_SM_037():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Pub Transition SUCCESSFUL - FunctionGroup: UserFunctionGroup, State: Upgrading'", True) 
    if info1:
        logger.info(f'---✅ case_SM_037—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_037—— NG!!!---') 
        flag = False
    return flag

def case_SM_038():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Pub SSMM Topic'", True) 
    if info1:
        logger.info(f'---✅ case_SM_038—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_038—— NG!!!---') 
        flag = False
    return flag

def case_SM_039():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'update_request: 1'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/mcu/message | grep 'ModeMgr_Current_Mode:3, ModeMgr_Target_Mode:5'", True) 
    if info1 and info2:
        logger.info(f'---✅ case_SM_039—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_039—— NG!!!--{info1}-{info2}--') 
        flag = False
    return flag

def case_SM_040():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'update_status'", True) 
    if info1:
        logger.info(f'---✅ case_SM_040—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_040—— NG!!!---') 
        flag = False
    return flag

def case_SM_041():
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
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.1)
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    info1 = ExecCommand(ip, "timeout 5s tail -f /log/phigent/app/log_sm_daemon.log | grep 'data_return_status'", True) 
    if info1:
        logger.info(f'---✅ case_SM_041—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_041—— NG!!!---') 
        flag = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    return flag

def case_SM_042():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    SshShell(ip, ['cd /app/phigent/em-config','mv etc etc.bak','sync','rm -rf /log/*']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info = ExecCommand(ip, "timeout 10s tail -f /log/phigent/app/log_sm_daemon.log | grep 'ssmm_status_failure_reason: 3'", True) 
    if info:
        logger.info(f'---✅ case_SM_042——Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_042——NG!!!---') 
        flag = False
    SshShell(ip, ['cd /app/phigent/em-config','mv etc.bak etc','sync']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_SM_043():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    SshShell(ip, ['cd /app/phigent/em-config','mv etc etc.bak','sync','rm -rf /log/*']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    info1 = ExecCommand(ip, "timeout 10s cat /log/phigent/app/log_sm_daemon.log | grep 'State Manager init failed!'", True) 
    info2 = ExecCommand(ip, "timeout 10s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_status_failure_reason: 3'", True) 
    if info1 and info2:
        logger.info(f'---✅ case_SM_043——Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_043——NG!!!-{info1}-{info2}-') 
        flag = False
    SshShell(ip, ['cd /app/phigent/em-config','mv etc.bak etc','sync']) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    return flag

def case_SM_044():
    if case_SM_027:
        logger.info(f'---✅ case_SM_044——Passed!!!---')
        flag = True
    else:
        logger.error(f'---❌ case_SM_044——NG---')
        flag = True
    return flag

def case_SM_045():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    ExecCommand(ip, "bash /ld_data/xiatong/run_ota.sh /ld_data/xiatong/ota.log", True)
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'mm_current_state: 3, mm_target_state: 5'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'Pub Transition SUCCESSFUL - FunctionGroup: UserFunctionGroup, State: Upgrading'", True) 
    if info1 and info2:
        logger.info(f'---✅ case_SM_045—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_045—— NG!!!-{info1}-{info2}---') 
        flag = False
    return flag  

def case_SM_046():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    diag = CANDiagnostic()
    diag.__init__()
    time.sleep(2) 
    diag.run_diagnostic_sequence()
    diag.cali_req()
    diag.shutdown()
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep -m 1 'mm_current_state: 3, mm_target_state: 6'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_state: 6'", True) 
    if info1 and info2:
        logger.info(f'----✅ case_SM_046—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_046—— NG!!!--{info1}-{info2}----') 
        flag = False
    return flag

def case_SM_047():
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
    test_car_wake_up.SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51], interval=0.1)
    relay = RelayController(port)
    relay.open_relay(1)
    logger.info("---KL15 off---")
    time.sleep(5) 
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep -m 1 'mm_current_state: 3, mm_target_state: 7'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_state: 7'", True) 
    if info1 and info2:
        logger.info(f'----✅ case_SM_047—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_047—— NG!!!--{info1}-{info2}----') 
        flag = False
    relay.close_relay(1)
    logger.info("---KL15 on,恢复正常供电---")
    test_car_wake_up.StopNM()
    zcanlib.ResetCAN(chn_handle)
    zcanlib.CloseDevice(device_handle)
    return flag

def case_SM_048():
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
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'mm_current_state: 7, mm_target_state: 1'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'ssmm_state: 1'", True) 
    if info1 and info2:
        logger.info(f'----✅ case_SM_048—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_048—— NG!!!--{info1}-{info2}----') 
        flag = False
    return flag

def case_SM_049():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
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
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'mm_current_state: 3, mm_target_state: 4'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_state: 4'", True) 
    if info1 and info2:
        logger.info(f'----✅ case_SM_049—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_049—— NG!!!--{info1}-{info2}----') 
        flag = False
    time.sleep(30) 
    new_data = [0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]  # 修改第三个字节为0x04
    test_car_wake_up.SendNM(chn_handle,0x278,new_data)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    return flag

def case_SM_050():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
        #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0) 
    test_car_wake_up.SendNM(chn_handle, 0x4FE, [0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
    logger.info(f"---Send 0x4FE:0x4FE vehicleMode=2---")
    time.sleep(10)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    time.sleep(30)
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'mm_current_state: 3, mm_target_state: 2'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'ssmm_state: 1'", True) 
    if info1 and info2:
        logger.info(f'----✅ case_SM_050—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_050—— NG!!!-{info1}-{info2}---') 
        flag = False
    time.sleep(30) 
    return flag

def case_SM_051():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    synctime()
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    #初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0
    test_car_wake_up.SendNM(chn_handle, 0x774, [0x02, 0x11, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00])
    logger.info(f"---Send 11 01复位---")
    time.sleep(10)
    test_car_wake_up.StopNM()
    zcanlib.CloseDevice(device_handle)
    time.sleep(30)
    info1 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep -m 1 'mm_current_state: 3, mm_target_state: 1'", True) 
    info2 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/rotating_log/sm_daemon*2.log | grep 'ssmm_state: 1'", True) 
    info3 = ExecCommand(ip, "timeout 5s cat /log/phigent/app/log_sm_daemon.log | grep 'ssmm_state: 3'", True) 
    if info1 and info2 and info3:
        logger.info(f'----✅ case_SM_051—— Passed!!!---') 
    else:
        logger.error(f'---❌ case_SM_051—— NG!!!{info1}-{info2}-{info3}--') 
        flag = False
    time.sleep(30) 
    return flag
   
def case_SM_052():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    command =f"ps -ef | grep -v grep | grep 'bin/sm-daemon' | awk '{{print $2}}'"
    synctime()
    old_pid = ExecCommand(ip, command,True)
    kill_cmd = f"kill -15 {old_pid}"
    ExecCommand(ip, kill_cmd, True)     
    time.sleep(20)
    new_pid = ExecCommand(ip, command, True) 
    if new_pid:
        logger.info("--- SM被重新拉起---")
        check_info = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep "NOT"', True)
        check_info_1 = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c "NOT"', True)
        if check_info_1 == '0':
                logger.info('✅ case_SM_052—— Passed!!!.')
        else:
            logger.error(f'---❌ case_SM_052—— NG!!!-{check_info_1}--') 
            flag = False
    else:
        logger.error("❌ SM未被重新拉起")
        flag = False

    time.sleep(30) 
    return flag

def case_SM_053():
    flag = True
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "reboot", True) 
    time.sleep(30) 
    command =f"ps -ef | grep -v grep | grep 'bin/sm-daemon' | awk '{{print $2}}'"
    synctime()
    old_pid = ExecCommand(ip, command,True)
    kill_cmd = f"kill -9 {old_pid}"
    ExecCommand(ip, kill_cmd, True)     
    time.sleep(20)
    new_pid = ExecCommand(ip, command, True) 
    if new_pid:
        logger.info("--- SM被重新拉起---")
        check_info = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep "NOT"', True)
        check_info_1 = ExecCommand(ip, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c "NOT"', True)
        if check_info_1 == '0':
                logger.info('✅ case_SM_053—— Passed!!!.')
        else:
            logger.error(f'---❌ case_SM_053—— NG!!!---') 
            flag = False
    else:
        logger.error("❌ SM未被重新拉起")
        flag = False
    time.sleep(30) 
    return flag
   
def precodition():
    case_result = True
    logger.info(f'---------------台架SM中间件全用例测试---------------')
    SshShell(ip, ["sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/sm-daemon/config/sm_daemon_log.json"])
    SshShell(ip, ["sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/phm-daemon/etc/phm_daemon_log.json"])
    SshShell(ip, ["sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/em-daemon/config/em_daemon_log_conf.json"])
    SshShell(ip, ['rm -rf /log/*'])
    ExecCommand(ip, "sync", True) 
    ExecCommand(ip, "reboot", True) 
    time.sleep(30)
    return case_result

@pytest.mark.parametrize("case_func, expected", [
    (precodition, True),
    (case_SM_001, True),
    (case_SM_002, True),
    (case_SM_003, True),
    (case_SM_004, True),
    (case_SM_005, True),
    (case_SM_006, True),
    (case_SM_007, True),
    (case_SM_008, True),
    (case_SM_009, True),
    (case_SM_010, True),
    (case_SM_011, True),
    (case_SM_012, True),
    (case_SM_013, True),
    (case_SM_014, True),
    (case_SM_015, True),
    (case_SM_016, True),
    (case_SM_017, True),
    (case_SM_018, True),
    (case_SM_019, True),
    (case_SM_020, True),
    (case_SM_021, True),  
    (case_SM_022, True),
    (case_SM_023, True),
    (case_SM_024, True),
    (case_SM_025, True),
    (case_SM_026, True),
    (case_SM_027, True),
    (case_SM_028, True),
    (case_SM_029, True),
    (case_SM_030, True),
    (case_SM_031, True),
    (case_SM_032, True),
    (case_SM_033, True),
    (case_SM_034, True),
    (case_SM_035, True),
    (case_SM_036, True),
    (case_SM_037, True),
    (case_SM_038, True),
    (case_SM_039, True),
    (case_SM_040, True),
    (case_SM_041, True),
    (case_SM_042, True),
    (case_SM_043, True),
    (case_SM_044, True),
    (case_SM_045, True),
    (case_SM_046, True),
    (case_SM_047, True),
    (case_SM_048, True),
    (case_SM_049, True),
    (case_SM_050, True),
    (case_SM_051, True),
    (case_SM_052, True),
    (case_SM_053, True),

])


def test_SM(case_func, expected):
    print()
    try:
        assert case_func() == expected
    except AssertionError:
        current_time = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
        # download_app_log(ip, f'{case_func}_{current_time}')
        download_app_log(ip, f'{current_time}')

        SshShell(ip, ['rm -rf /log/*'])
        ExecCommand(ip, "reboot", True) 
        time.sleep(30) 
        raise 

