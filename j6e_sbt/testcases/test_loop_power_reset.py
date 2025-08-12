# @Created at: 2025/02/07 14:58:53
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: 上下电测试 https://hav4xarv6k.feishu.cn/docx/S43YdyKIIo02fdx5vg2c1MpbnHd?pre_pathname=%2Fdrive%2Ffolder%2FSkkRf6rxTl7LqmdOVpQcpoh8nJc

import pytest
import threading
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.serialLog_control import SerialLogger
# 192.168.8.129台架，使用继电器1,2
ip_tb129 = "ADCU_A_1000_3"
ip_tb126 = "ADCU_A_1000_0"
ip_tb123 = "ADCU_A_1000_3"
kl30_chn = 1
kl15_chn = 2
ip_list = [ip_tb129, ip_tb126]
reset_times_kl15 = args['kl15_reset_times']
reset_times_kl30 = args['kl30_reset_times']
relay_com = args['relay_com']
serial_com = args['serial_com_mcu']
kl30_off_timeout = 10

def check_kl30on_items(ip, index, reset_time, l_ssh_ok_delay, case_result_list):
    adcu_normal_time = PingIp(ip)
    flag = True
    if adcu_normal_time:
        l_ssh_ok_delay.append(adcu_normal_time)
        logger.info(f"---{index} Enter Normal State, ADCU ssh online! delay: {adcu_normal_time} s ---")
        if Chk_items_after_power_on(ip):
            logger.info(f"---{index} Check all items OK")
        else:
            flag = False
            logger.error(f"---{index} Check all items NOK")
    else:
        logger.error(f"---{index} Can not Enter Normal State, ADCU ssh offline!---")
        flag = False

    if flag:
        logger.info(f'---------------{index} Pass-KL30 reset times:({reset_time}/{reset_times_kl30})')
    else:
        case_result_list[index] = False
        logger.error(f'---------------{index} Fail-KL30 reset times:({reset_time}/{reset_times_kl30})')
        download_app_log(ip, f'KL30on_{index}_{reset_time}')

def check_kl15on_items(ip, index, reset_time, l_ssh_ok_delay, case_result_list):
    adcu_normal_time = PingIp(ip)
    flag = True
    if adcu_normal_time:
        modify_datetime(ip)
        l_ssh_ok_delay.append(adcu_normal_time)
        logger.info(f"---{index} Enter Normal State, ADCU ssh online! delay: {adcu_normal_time} s ---")
        if Chk_items_after_power_on(ip):
            logger.info(f"---{index} Check all items OK")
        else:
            flag = False
            logger.error(f"---{index} Check all items NOK")
    else:
        logger.error(f"---{index} Can not Enter Normal State, ADCU ssh offline!---")
        flag = False

    if flag:
        logger.info(f'---------------{index} Pass-KL15-ON,reset times:({reset_time}/{reset_times_kl15})')
    else:
        case_result_list[index] = False
        logger.error(f'---------------{index} Fail-KL15-ON,reset times:({reset_time}/{reset_times_kl15})')
        

def check_kl15off_items(ip, index, reset_time, l_ssh_nok_delay, case_result_list):
    flag = True
    adcu_sleep_time = NotPingIp(ip)
    if adcu_sleep_time and adcu_sleep_time < 30:
        l_ssh_nok_delay.append(adcu_sleep_time)
        logger.info(f"---{index} Enter Sleep State, ADCU ssh offline! delay: {adcu_sleep_time} s ---")
    else:
        logger.error(f"---{index} Can not Enter Sleep State within 30 s! delay: {adcu_sleep_time} s---")
        flag = False
    if flag:
        logger.info(f'---------------{index} Pass-KL15 off reset times:({reset_time}/{reset_times_kl15})')
    else:
        case_result_list[index] = False
        logger.error(f'---------------{index} Fail-KL15 off reset times:({reset_time}/{reset_times_kl15})')
        # download_app_log(ip, f'KL15off_{index}_{reset_time}')



def PowerReset_test_kl30_2tb():
    
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run KL30 On/Off steps: {current_function_name}')
    l_ssh_ok_delay = []
    l_node_ok_delay = []
    l_soc_serial_ok_delay = []
    relay = RelayController(relay_com)
    # ComLog = SerialLogger()

    # 打开 SOC 串口的日志记录
    # Soc_serial_log = os.path.join(args['test_version_data'], 'soc_com4.log')
    # ComLog.open_com_record("COM4", Soc_serial_log)
    # # 打开 MCU COM6 串口的日志记录
    # Mcu_serial_log = os.path.join(args['test_version_data'], 'mcu_com4.log')
    # ComLog.open_com_record("COM4", Mcu_serial_log)

    for reset_time in range(reset_times_kl30):
        
        logger.info(f'---------------KL30 reset times:({reset_time}/{reset_times_kl30})')
        case_result_list = [True,True]
        clear_app_log(ip_tb129)
        clear_app_log(ip_tb126)
        threads = []
        reset_kl30(relay, kl30_chn, kl30_off_timeout)
        for i in range(2):
            thread = threading.Thread(target=check_kl30on_items, args=(ip_list[i], i, reset_time, l_ssh_ok_delay, case_result_list))
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        # 两个IP都执行完毕后，执行下一步
        if all(case_result_list):
            logger.info("---------------All Test Bench KL30 reset OK. Proceed to the next loop.")
        else:
            case_result = False
            logger.error("---------------Not ALL Test Bench KL30 reset OK!!!")
           
    # ComLog.close_com_record("COM7")
    # ComLog.close_com_record("COM4")
    # # logger.info(f'------All processes are online, reset times:({reset_times}/{reset_times_kl30})')
    logger.info(f'------Totally SSH to ADCU delay: max={np.max(l_ssh_ok_delay)} min={np.min(l_ssh_ok_delay)} p99={np.percentile(l_ssh_ok_delay, 99)} (s)')
    # logger.info(f'------Totally SOC Serial OK delay: max-{np.max(l_soc_serial_ok_delay)} min-{np.min(l_soc_serial_ok_delay)} p99-{np.percentile(l_soc_serial_ok_delay, 99)} (s)')
    # logger.info(f'------Totally All node online delay: max-{np.max(l_node_ok_delay)} min-{np.min(l_node_ok_delay)} p99-{np.percentile(l_node_ok_delay, 99)} (s)')
    # # draw pic
    # ssh_ok_times = list(range(len(l_ssh_ok_delay)))
    # plt = draw_plt(ssh_ok_times, l_ssh_ok_delay, title='ssh_ok_delay', xlabel='KL30_Reset_Times', ylabel='(s)')
    # plt.savefig(os.path.join(args['test_version_data'], f'{current_function_name}.png'))
    relay.close_serial()
    return case_result 

def PowerReset_test_kl15_2tb():
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run KL15 On/Off steps: {current_function_name}')
    l_sleep_delay = []
    l_normal_delay = []
    relay = RelayController(relay_com)
    clear_app_log(ip_tb129)
    clear_app_log(ip_tb126)
    for reset_time in range(reset_times_kl15):
        logger.info(f'---------------KL15 reset times:({reset_time}/{reset_times_kl15})')
        case_result_list = [True,True]
        
        # KL15 off, relay open
        relay.open_relay(kl15_chn)
        
        # 计算进程全部下线时间？
        logger.info(f"---KL15 off---")
        threads_0 = []
        for i in range(2):
            thread_0 = threading.Thread(target=check_kl15off_items, args=(ip_list[i], i, reset_time, l_sleep_delay, case_result_list))
            threads_0.append(thread_0)
            thread_0.start()

        for thread_0 in threads_0:
            thread_0.join()

        # 两个IP都执行完毕后，执行下一步
        if all(case_result_list):
            logger.info("---------------All Test Bench KL15 OFF OK. Proceed to the next loop.")
        else:
            case_result = False
            logger.error("---------------Not ALL Test Bench KL15 OFF OK!!!")


        relay.close_relay(kl15_chn)
        logger.info(f"---KL15 on---")
        threads = []
        for i in range(2):
            thread = threading.Thread(target=check_kl15on_items, args=(ip_list[i], i, reset_time, l_normal_delay, case_result_list))
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        # 两个IP都执行完毕后，执行下一步
        if all(case_result_list):
            logger.info("---------------All Test Bench KL15 ON OK. Proceed to the next loop.")
        else:
            case_result = False
            logger.error("---------------Not ALL Test Bench KL15 ON NOK!!!")
           

        
    
    logger.info(f'------Totally ADCU Sleep delay: max={np.max(l_sleep_delay)} min={np.min(l_sleep_delay)} p99={np.percentile(l_sleep_delay, 99)} (s)')
    logger.info(f'------Totally ADCU Normal delay: max={np.max(l_normal_delay)} min={np.min(l_normal_delay)} p99={np.percentile(l_normal_delay, 99)} (s)')
    return case_result


def PowerReset_test_kl15():
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run KL15 On/Off steps: {current_function_name}')
    l_sleep_delay = []
    l_normal_delay = []
    
    modify_em_log_level(ip_tb123)
    close_timesync(ip_tb123)
    relay = RelayController(relay_com)
    seriallogger = SerialLogger()
    current_time = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
    mcu_serial_log = os.path.join(args['test_version_data'], f'{current_time}_mcu_serial.log')
    seriallogger.open_com_record(serial_com, mcu_serial_log)
    # 第一次要做ABSync
    for reset_time in range(reset_times_kl15):
        logger.info(f'---------------KL15 reset times:({reset_time}/{reset_times_kl15})')
        case_result_list = [True]
        # KL15 off, relay open
        relay.open_relay(kl15_chn)
        t_kl15_off = time.time()
        logger.info(f"---KL15 off---")
        
        # 定义监控任务列表（可扩展）
        monitor_tasks = [
            {   # 任务1
                "target": "Normal To DataReturn Enter Suc",
                "timeout": 10,
                "success_msg": "进入DataReturn成功: {}"
            },
            {   # 任务2
                "target": "DataReturn To Presleep Enter Suc",
                "timeout": 40,
                "success_msg": "进入Presleep成功: {}"
            },
            {   # 任务3
                "target": "PreSleep To DeepSleep Enter Suc",
                "timeout": 5,
                "success_msg": "进入DeepSleep成功: {}"
            }
        ]
        initial_log_size = os.path.getsize(mcu_serial_log)  # 记录初始日志大小
        # 统一处理监控任务
        for task in monitor_tasks:
            found = seriallogger.start_monitoring(
                target_string=task["target"],
                timeout=task["timeout"],
                initial_size=initial_log_size  # 所有任务从初始位置开始监控
            )
            if found:
                t_check = Get_timestamp_from_log(seriallogger.get_found_line()) - t_kl15_off
                logger.info(task["success_msg"].format(seriallogger.get_found_line()))
                logger.info(f'kl15下电后 {t_check}s')
            else:
                # case_result_list[0] = False
                logger.error(f"未检测到: {task['target']}")
        # check_kl15off_items(ip_tb123, 0, reset_time, l_sleep_delay, case_result_list)
    

        # if all(case_result_list):
        #     logger.info("---------------Test Bench KL15 OFF OK. Proceed to the next loop.")
        # else:
        #     case_result = False
        #     logger.error("---------------Test Bench KL15 OFF OK!!!")


        relay.close_relay(kl15_chn)
        t_kl15_on = time.time()
        logger.info(f"---KL15 on---")
        monitor_tasks = [
            {   # 任务1
                "target": "ModeMgr_Current_Mode:3",
                "timeout": 60,
                "success_msg": "进入Normal成功: {}"
            }
        ]
        initial_log_size = os.path.getsize(mcu_serial_log)  # 记录初始日志大小
        # 统一处理监控任务
        for task in monitor_tasks:
            found = seriallogger.start_monitoring(
                target_string=task["target"],
                timeout=task["timeout"],
                initial_size=initial_log_size  # 所有任务从初始位置开始监控
            )
            if found:
                t_check = Get_timestamp_from_log(seriallogger.get_found_line()) - t_kl15_on
                logger.info(task["success_msg"].format(seriallogger.get_found_line()))
                logger.info(f'kl15上电后 {t_check}s')
            else:
                logger.error(f"未检测到: {task['target']}")

        check_kl15on_items(ip_tb123, 0, reset_time, l_normal_delay, case_result_list)

        if all(case_result_list):
            logger.info(f"---------------Pass-KL15-OFF/ON,reset times:({reset_time}/{reset_times_kl15})")
        else:
            case_result = False
            download_app_log(ip_tb123, f'KL15_0_{reset_time}')
            logger.error(f"---------------Fail-KL15-OFF/ON,reset times:({reset_time}/{reset_times_kl15})")
        # 下电有问题，第二次上电再抓log
        # errorhook后，kl30下电后再上电抓log   

    seriallogger.close_com_record(serial_com)
    # logger.info(f'------Totally ADCU Sleep delay: max={np.max(l_sleep_delay)} min={np.min(l_sleep_delay)} p99={np.percentile(l_sleep_delay, 99)} (s)')
    # logger.info(f'------Totally ADCU Normal delay: max={np.max(l_normal_delay)} min={np.min(l_normal_delay)} p99={np.percentile(l_normal_delay, 99)} (s)')
    return case_result


def test():
    
    case_result = True
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run KL15 On/Off steps: {current_function_name}')
    l_sleep_delay = []
    l_normal_delay = []

    modify_em_log_level(ip_tb123)
    close_timesync(ip_tb123)
    
    relay = RelayController(relay_com)
    seriallogger = SerialLogger()
    current_time = datetime.now().strftime("%Y_%m_%d-%H_%M_%S")
    mcu_serial_log = os.path.join(args['test_version_data'], f'{current_time}_mcu_serial.log')
    seriallogger.open_com_record(serial_com, mcu_serial_log)

    for reset_time in range(reset_times_kl15):
        logger.info(f'---------------KL15 reset times:({reset_time}/{reset_times_kl15})')
        case_result_list = [True]
        # KL15 off, relay open
        relay.open_relay(kl15_chn)
        return
        t_kl15_off = time.time()
        logger.info(f"---KL15 off---")
        
        
        check_kl15off_items(ip_tb123, 0, reset_time, l_sleep_delay, case_result_list)
    

        # if all(case_result_list):
        #     logger.info("---------------Test Bench KL15 OFF OK. Proceed to the next loop.")
        # else:
        #     case_result = False
        #     logger.error("---------------Test Bench KL15 OFF OK!!!")


        relay.close_relay(kl15_chn)
        
        logger.info(f"---KL15 on---")
       
        check_kl15on_items(ip_tb123, 0, reset_time, l_normal_delay, case_result_list)

        if all(case_result_list):
            logger.info(f"---------------Pass-KL15-OFF/ON,reset times:({reset_time}/{reset_times_kl15}.")
        else:
            case_result = False
            download_app_log(ip_tb123, f'KL15_0_{reset_time}')
            logger.error(f"---------------Fail-KL15-OFF/ON,reset times:({reset_time}/{reset_times_kl15}")
        # 日志拷贝策略
        # 每次下电和

    seriallogger.close_com_record(serial_com)
    # logger.info(f'------Totally ADCU Sleep delay: max={np.max(l_sleep_delay)} min={np.min(l_sleep_delay)} p99={np.percentile(l_sleep_delay, 99)} (s)')
    # logger.info(f'------Totally ADCU Normal delay: max={np.max(l_normal_delay)} min={np.min(l_normal_delay)} p99={np.percentile(l_normal_delay, 99)} (s)')
    return case_result

@pytest.mark.parametrize("case_func, expected", [
    (PowerReset_test_kl15_2tb, True),
    (PowerReset_test_kl30_2tb, True),
    (PowerReset_test_kl15, True),
    (test, True)
    
])

def test_power_reset(case_func, expected):
    print()
    assert case_func() == expected