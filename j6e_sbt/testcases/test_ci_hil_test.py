# @Created at: 2025/02/07 14:58:53
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: 自动下载制定daily版本，并刷写ADCu

import pytest
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from tools.download_fota_package import *

ip = "ADCU_A_1000"
sw_folder_path = args['test_version_data'] + r'\fota_package'
sw_file_path = None

def Precon1_download_software():
    case_result = True
    global sw_file_path
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run Precondition steps: {current_function_name}')
    username = os.environ.get("MY_APP_USERNAME")
    password = os.environ.get("MY_APP_PASSWORD")
    
    if not os.path.exists(sw_folder_path):
        try:
            # 创建文件夹
            os.makedirs(sw_folder_path)
            logger.info(f"文件夹 {sw_folder_path} 已创建。")
        except FileExistsError:
            logger.error(f"文件夹 {sw_folder_path} 在创建过程中已存在。")
        except OSError as e:
            logger.error(f"创建文件夹 {sw_folder_path} 时出错: {e}")
    
    
    current_date = datetime.date.today()
    date_today = current_date.strftime("%Y-%m-%d")
    logger.info(f'target date: {date_today}')
    
    daily = None
    while True:
        if daily is None:
            daily = get_daily_package(date_today, username, password)
            if daily is None:
                time.sleep(300)
                continue
        if (daily is not None):
            logger.info(f'target fota.zip: {daily}')
            break

    time.sleep(60)
    daily_url = 'https://adasdevops.voyah.cn/devcloud/api/v3/generic-artifacts/j6e-plat/j6e-plat-vexus-dev?artifactUrl=/OtaPackage_Daily_BSample/aarch64-horizon-linux-gcc-12.2.0/'

    file_name = daily
    file_url = f'{daily_url}{daily}'

    sw_file_path = os.path.join(sw_folder_path, file_name)
    # 判断是否已经下载过了
    if os.path.exists(sw_file_path):
        logger.info(f'------{sw_file_path} already exists. Skipping download.')
    else:
        download_file(file_url, sw_file_path)
    return case_result

def Precon2_flash_adcu():
    case_result = True
    global sw_file_path
    reboot_time = 0
    current_function_name = inspect.currentframe().f_code.co_name
    logger.info(f'---------------Run Precondition testcase: {current_function_name}')
    # 推包
    SshScp(ip, [[sw_file_path, f'/ota/package/fota.zip', 'push']])
    ota_sw_str = get_sw_version_str(sw_file_path)
    
    while True:
        reboot_adcu(ip)
        reboot_time+=1
        if PingIp(ip):
            # 刷写前检查
            ps_command_0 = "timeout 30 bash -c 'while true; do if ps -ef | grep -q \"[f]ile_installer\"; then echo \"file_installer online\"; break; fi; sleep 1; done'"
            ps_command_1 = "timeout 60 bash -c 'while ! grep -q \"keepRunning:1\" /log/usr/message; do sleep 1; done && echo \"file_installer init OK\"'"
            check_items = [
                SshShell(ip, [ps_command_0], "file_installer online"),
                SshShell(ip, [ps_command_1], "file_installer init OK"),
                Chk_J6e_Node(ip)
            ]
            # 需要检查进程在线
            if all(check_items):
                logger.info(f'file_installer online, init OK, all node online!')                  
                # 开始刷写
                if run_ota_tool(ip):
                    reboot_adcu(ip)
                    if PingIp(ip) and ExecCommand(ip, 'cat /etc/version', True) == ota_sw_str:
                        logger.info(f'------OTA to {ota_sw_str} successfully.')
                    else:
                        case_result = False
                        logger.error(f'------OTA Steps OK, but sw version not {ota_sw_str} after reboot!!!')
                else:
                    case_result = False
                    logger.error(f'------OTA Steps run failed!!!') 
                break
            else:
                # 重启5次，知道满足刷写要求
                if reboot_time > 5:
                    case_result = False
                    logger.error(f'file_installer not online or init NOK or somenode not online after 5 times reboot!!!!')  
                    break 
        else:
            case_result = False
            logger.error(f'------Can not ssh to ADCU after reboot!!!')
            break
    # 刷写
    if PingIp(ip):
        
        # 刷写前检查
        ps_command_0 = "timeout 30 bash -c 'while true; do if ps -ef | grep -q \"[f]ile_installer\"; then echo \"file_installer online\"; break; fi; sleep 1; done'"
        ps_command_1 = "timeout 60 bash -c 'while ! grep -q \"keepRunning:1\" /log/usr/message; do sleep 1; done && echo \"file_installer init OK\"'"
        check_items = [
            SshShell(ip, [ps_command_0], "file_installer online"),
            SshShell(ip, [ps_command_1], "file_installer init OK"),
            Chk_J6e_Node(ip)
        ]
        # 需要检查进程在线
        # 
        if all(check_items):
            logger.info(f'file_installer online, init OK, all node online!')                  

            # 开始刷写
            if run_ota_tool(ip):
                reboot_adcu(ip)
                if ExecCommand(ip, 'cat /etc/version', True) == ota_sw_str:
                    logger.info(f'------OTA to {ota_sw_str} successfully.')
                else:
                    case_result = False
                    logger.error(f'------OTA Steps OK, but sw version not {ota_sw_str} after reboot!!!')
            else:
                case_result = False
                logger.error(f'------OTA Steps run failed!!!') 
        else:

            if reboot_time > 5:
                case_result = False
                logger.error(f'file_installer not online or init NOK or somenode not online after 5 times reboot!!!!')      
    else:
        case_result = False
        logger.error(f'------Can not ssh to ADCU after reboot!!!')

    return case_result

def Precon3_run_canoe():
    logger.info(f'------daily task begin run!!!')
    logger.info(f'------task run OK!!!')
    return True


@pytest.mark.parametrize("case_func, expected", [
    (Precon1_download_software, True),
    (Precon2_flash_adcu, True),
    (Precon3_run_canoe, True)

])

def test_precondition(case_func, expected):
    print()
    assert case_func() == expected