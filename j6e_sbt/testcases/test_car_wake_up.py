# @Created at: 2025/02/07 14:58:53
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: 实车休眠唤醒测试

import pytest
import threading
import sys
import os
# 获取当前文件的绝对路径
current_file_path = os.path.abspath(__file__)
# D:\BAKFILE\vs-dr-xiatong\桌面\yipengwu\j6e_sbt\testcases\test_process_restart.py
# 定位到项目根目录（j6e_sbt）
project_root = os.path.dirname(os.path.dirname(current_file_path))
# 将项目根目录添加到模块搜索路径
sys.path.insert(0, project_root)
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from tools.can_zlg.zlgcan import *

ip = "ADCU_B_1000_T4"
# ip = "ADCU_A_1000_4"
# ip = "ADCU_A_1000_2"
reset_times = 1000

zcanlib = ZCAN()
# 全局线程管理变量
nm_threads = []  # 存储所有NM发送线程 (thread, event, can_id)
nm_threads_lock = threading.Lock()  # 新增：保护nm_threads的专用锁
can_lock = threading.Lock()  # CAN发送锁保持不变


def SendNM(chn_handle, can_id, data, interval=0.1):
    """
    启动NM消息发送线程（支持多路同时发送）
    改进：自动停止相同CAN ID的旧线程
    """
    # ========================== 停止旧线程 ==========================
    with nm_threads_lock:
        # 找出所有相同CAN ID的线程记录
        to_stop = [entry for entry in nm_threads if entry[2] == can_id]
        
        # 设置停止事件并移出列表
        for entry in to_stop:
            _, event, _ = entry
            event.set()
            nm_threads.remove(entry)  # 立即从列表移除
    # 等待旧线程实际退出（避免资源竞争）
    for entry in to_stop:
        thread, _, cid = entry
        thread.join(timeout=1.0)
        if thread.is_alive():
            logger.warning(f"旧线程清理超时 | CAN-ID: {cid:#X}")
        else:
            logger.debug(f"成功清理旧线程 | CAN-ID: {cid:#X}")


    # ========================== 启动新线程 ==========================
    stop_event = threading.Event()
    
    # 定义线程任务函数
    def nm_sending_task(event, chn, id, payload, period):
        msg = ZCAN_Transmit_Data()
        msg.transmit_type = 0
        msg.frame.eff = 0
        msg.frame.rtr = 0
        msg.frame.can_id = id
        msg.frame.can_dlc = len(payload)
        msg.frame.data[:len(payload)] = payload
        
        logger.info(f"NM发送线程启动 | CAN-ID: {id:#X} | 数据: {bytes(payload).hex()}")
        while not event.is_set():
            with can_lock:  # 保证CAN发送原子性
                ret = zcanlib.Transmit(chn, msg, 1)
                if ret != 1:
                    logger.error(f"NM发送失败 | CAN-ID: {id:#X} | 错误码: {ret}")
            time.sleep(period)
        logger.info(f"NM发送停止 | CAN-ID: {id:#X}")

    # 创建并启动线程
    thread = threading.Thread(
        target=nm_sending_task,
        args=(stop_event, chn_handle, can_id, data, interval),
        name=f"NM_Sender_{can_id:#X}",
        daemon=True )
    thread.start()
    
     # 记录新线程信息（线程安全操作）
    with nm_threads_lock:
        nm_threads.append( (thread, stop_event, can_id) )
    logger.info(f"已启动NM发送 | CAN-ID: {can_id:#X} | 间隔: {interval}s")


def StopNM():
    """停止所有NM消息发送"""
    global nm_threads
    logger.info(f"正在停止{len(nm_threads)}个NM发送线程...")
    
    # 设置所有事件停止标志
    for _, event, can_id in nm_threads:
        event.set()
        logger.debug(f"已发送停止信号 | CAN-ID: {can_id:#X}")
    
    # 等待所有线程退出
    alive_threads = []
    for thread, _, can_id in nm_threads:
        thread.join(timeout=2.0)
        if thread.is_alive():
            alive_threads.append(can_id)
            logger.error(f"线程停止超时 | CAN-ID: {can_id:#X}")
    
    # 清理已停止的线程记录
    if not alive_threads:
        nm_threads.clear()
        logger.info("所有NM线程已正常停止")
    else:
        # 保留未停止的线程记录
        nm_threads = [t for t in nm_threads if t[2] in alive_threads]
        logger.error(f"以下NM线程未正常停止: {[hex(cid) for cid in alive_threads]}")

def h56d_sleep_wakeup_test():

    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------实车反复休眠唤醒测试---------------')
    l_sleep_delay = []
    l_normal_delay = []
    #
    # 休眠前手动改一下em配置
    # modify_em_log_level(ip)
    
    # 初始化设备
    device_handle = zcanlib.OpenDevice(ZCAN_USBCANFD_200U, 0, 0)
    if device_handle == 0:
        logger.error("打开周立功设备失败")
        exit(1)
    # 初始化通道（复用已有的canfd_start函数）
    chn_handle = canfd_start(zcanlib, device_handle, 0)  # 假设通道0

    # 主测试循环
    for reset_time in range(reset_times):
        logger.info(f'========测试循环:({reset_time}/{reset_times})========')
        
        try:
            # 发网络管理报文唤醒
            SendNM(chn_handle, 0x625, [0x25, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51])
            SendNM(chn_handle, 0x4FE, [0xFE, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], interval=1)
            logger.info(f"---Send NM---")
            adcu_normal_time = PingIp(ip)
            if adcu_normal_time:
                logger.info(f"---------------ADCU唤醒时间: {adcu_normal_time},reset times:({reset_time}/{reset_times})")
                # check_timesync(ip)
                if not Chk_items_after_power_on(ip):
                    case_result = False
                    download_app_log(ip, f'Power_reset_{reset_time}')

            else:
                case_result = False
                logger.info(f"---------------ADCU唤醒失败: 超5min未唤醒,reset times:({reset_time}/{reset_times})")
        finally:
            # 停止NM发送
            StopNM()
            logger.info(f"---Stop NM---")
            adcu_sleep_time = NotPingIp(ip)
            if adcu_sleep_time:
                logger.info(f"---------------ADCU休眠时间: {adcu_sleep_time},reset times:({reset_time}/{reset_times})")
            else:
                case_result = False
                logger.info(f"---------------ADCU休眠失败: 超5min未休眠,reset times:({reset_time}/{reset_times})")
                ExecCommand(ip, "reboot", True) 
            zcanlib.ResetCAN(chn_handle)
            zcanlib.CloseDevice(device_handle)
            print("设备资源已释放")
            time.sleep(200)
            
        
        

        # if all(case_result_list):
        #     logger.info(f"---------------Pass-KL15-OFF/ON,reset times:({reset_time}/{reset_times}.")
        # else:
        #     case_result = False
        #     download_app_log(ip, f'KL15_0_{reset_time}')
        #     logger.error(f"---------------Fail-KL15-OFF/ON,reset times:({reset_time}/{reset_times}")
        # 下电有问题，第二次上电再抓log
        # errorhook后，kl30下电后再上电抓log   
    # 清理资源
    # zcanlib.ResetCAN(chn_handle)
    # zcanlib.CloseDevice(device_handle)
    # print("设备资源已释放")
    
    # logger.info(f'------Totally ADCU Sleep delay: max={np.max(l_sleep_delay)} min={np.min(l_sleep_delay)} p99={np.percentile(l_sleep_delay, 99)} (s)')
    # logger.info(f'------Totally ADCU Normal delay: max={np.max(l_normal_delay)} min={np.min(l_normal_delay)} p99={np.percentile(l_normal_delay, 99)} (s)')
    return case_result




@pytest.mark.parametrize("case_func, expected", [
    (h56d_sleep_wakeup_test, True)
])

def test_wake_up(case_func, expected):
    print()
    assert case_func() == expected