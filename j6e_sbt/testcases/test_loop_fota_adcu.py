# @Created at: 2025/02/27 14:06:33
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here
import pytest
from scripts.func_testSet import *
from scripts.func_testChk import *
from scripts.func_testReport import *
from interface.ssh_script import *
from interface.serialLog_control import SerialLogger
ip_default = "ADCU_A_1000"
ip = 'ADCU_A_1000_3'
ota_times = args['ota_times']
# ota_sw_zip = '/ld_data/wuyipeng/FOTA_B_H56D_Ver0.71.01_20250212_00_all_in_one_signed_2025-03-12.zip'
# ota_sw_str = get_sw_version_str(ota_sw_zip)
ota_sw_str = '0.80.02-B release 20250328-194420'
run_ota_tool_times = 1000
run_ota_exception_times = 100


def log_and_copy_logs(ip, ota_time, args, error_message):
    """记录错误日志并拷贝日志文件"""
    logger.error(error_message)
    SshShell(ip, ['cd /map/wuyipeng', 
                  f'tar -czvf log_{ota_time}.tar.gz /log/',
                  f'tar -czvf log_app_{ota_time}.tar.gz /map/phigent/app/',
                  f'mv /map/wuyipeng/ota.log /map/wuyipeng/log_ota_{ota_time}.log'])
    SshScp(ip, [[f'/map/wuyipeng/log_{ota_time}.tar.gz', args['test_version_data'], 'pull'],
                [f'/map/wuyipeng/log_app_{ota_time}.tar.gz', args['test_version_data'], 'pull'],
                [f'/map/wuyipeng/log_ota_{ota_time}.log', args['test_version_data'], 'pull']])
    SshShell(ip, [f'rm /map/wuyipeng/log_*'])
# 测试ota工具稳定性，包括初始化等

def Ota_tool_robtest():
    case_result = True
    # relay = RelayController('COM9')
    # # 上下电
    # relay.open_relay()
    # logger.info("---KL30 off---")
    # time.sleep(10)
    # relay.close_relay()
    # logger.info("---KL30 on---")
    fail_times = 0
    if PingIp(ip):
        for runtime in range(run_ota_tool_times):
        
            logger.info(f'---------------Launch update_client times:({runtime}/{run_ota_tool_times})')
            
            info = ExecCommand(ip, 'timeout 5 bash /app/bin/updateclient/launch_update_client.sh', True)

            check_strings = ['InitializeProgress success', 
                            'SoC /etc/version', 
                            'Please select cmd: 0:exit,1:update all',
                            'Please select cmd: 0:exit,2:Terminate',
                            'Please select cmd: 0:exit,3:retry',
                            'Please select cmd: 0:exit,4:change bank',
                            'Please select cmd: 0:exit,5:get ecu soft version',
                            'Please select cmd: 0:exit,6:RollBack',
                            'Please select cmd: 0:exit,7:get working directory info',
                            'Please select cmd: 0:exit,8:get current update mode',
                            'Please select cmd: 0:exit,9:enter update mode',
                            'Please select cmd: 0:exit,a:power_reset_immediately',
                            'Please select cmd: 0:exit,b:power_reset_delay_10s',
                            'Please select cmd: 0:exit,c:get_FOTA_F189_Version',
                            'Please select cmd: 0:exit,d:only update adcu',
                            'Please select cmd: 0:exit,e:only update switch',
                            'Please select cmd: 0:exit,f:only update camera']

            if all(s in info for s in check_strings):
                logger.info(f'------Launch update_client OK.')
            else:
                case_result = False
                fail_times+=1
                logger.error(f'------Launch update_client NOK!!!')
            SshShell(ip, ['pkill -f -9 launch_update_client'])
        logger.info(f'------Launch update_client NOK times: {fail_times}.')
            
    # relay.close_serial()
    return case_result

# 反复刷写，从A刷到B，再刷到A
def Ota_Loop_A_B_A():
    case_result = True
    # 将目标SW2 fota包放入/ota/package
    
    version_info = ExecCommand(ip, 'cat /etc/version', True) 
    logger.info(f'Init SW version: {version_info}!')
    SshShell(ip, [f'cp /ota/package/fota.zip /ld_data/wuyipeng/'])
    ota_sw_str_0 = version_info
    ota_sw_zip_0 = '/ld_data/wuyipeng/fota.zip'
    relay = RelayController(relay_com)
    
    for ota_time in range(ota_times):
        
        # 根据循环次数的奇偶性决定刷写的目标版本
        if ota_time % 2 == 0:
            # 偶数次循环，从当前版本刷到目标版本
            ota_sw_zip = ota_sw_zip
            ota_sw_str = ota_sw_str
        else:
            # 奇数次循环，从目标版本刷到当前版本
            ota_sw_zip = ota_sw_zip_0
            ota_sw_str = ota_sw_str_0
        logger.info(f'---------------OTA times:({ota_time}/{ota_times})\n')
        logger.info(f'---------------Target Version: {ota_sw_str}')
        # 删除日志
        SshShell(ip, ['rm -rf /log/*'])
        # 上下电
        reset_kl30(relay, 3)
        # 刷写
        if PingIp(ip):
            # 刷写前检查
            ps_command = "timeout 30 bash -c 'while true; do if ps -ef | grep -q \"[f]ile_installer\"; then echo \"file_installer online\"; break; fi; sleep 1; done'"
            if SshShell(ip, [ps_command], "file_installer online"):
                if SshShell(ip, ['cat /log/usr/message | grep keepRunning'], "keepRunning:1"):
                    logger.info(f'file_installer online, init OK!')                  

                    # 开始刷写
                    if run_ota_tool(ip):
                        reset_kl30(relay, 3)
                        if PingIp(ip):
                            if SshShell(ip, ["cat /etc/version"], ota_sw_str):
                                logger.info(f'------OTA to {ota_sw_str} successfully.')
                            else:
                                case_result = False
                                log_and_copy_logs(ip, ota_time, args, f'------OTA to {ota_sw_str} failed!!!')
                        else:
                            case_result = False
                            logger.error(f'------Can not ssh to ADCU after OTA and KL30 reset!!!')
                    else:
                        case_result = False
                        log_and_copy_logs(ip, ota_time, args, f'------OTA Steps to {ota_sw_str} failed!!!')

                else:
                    case_result = False
                    log_and_copy_logs(ip, ota_time, args, f'file_installer online, but init NOK!!!')
                    continue  
            else:
                case_result = False
                log_and_copy_logs(ip, ota_time, args, f'file_installer not online!!!!')
                continue      
        else:
            logger.error(f'------Can not ssh to ADCU after KL30 reset!!!')

    relay.close_serial()
    return case_result

# 反复刷写，从X到A，再反复刷A
def Ota_Loop_X_A_A():
    case_result = True
    
    # 将目标fota包放入/ota/package
    # SshShell(ip, [f'cp {ota_sw_zip} /ota/package/fota.zip'])
    # init_version_info = ExecCommand(ip, 'cat /etc/version', True) 
    # logger.info(f'Init SW version: {init_version_info}!')
    for ota_time in range(ota_times):
        
        logger.info(f'---------------OTA times:({ota_time}/{ota_times})\n')
        logger.info(f'---------------Target Version: {ota_sw_str}')
        reboot_adcu(ip)
        
        # 刷写
        if PingIp(ip):
            # 刷写前检查
            time.sleep(10)
            ps_command_0 = "timeout 30 bash -c 'while true; do if ps -ef | grep -q \"[f]ile_installer\"; then echo \"file_installer online\"; break; fi; sleep 1; done'"
            ps_command_1 = "timeout 60 bash -c 'while ! grep -q \"keepRunning:1\" /log/usr/message; do sleep 1; done && echo \"file_installer init OK\"'"
            check_items = [
                SshShell(ip, [ps_command_0], "file_installer online"),
                SshShell(ip, [ps_command_1], "file_installer init OK"),
                Chk_J6e_Node(ip)
            ]
            if all(check_items):
                logger.info(f'file_installer online, init OK, all node online!')    
                # 按照张洋老师要求，上电等几分钟再刷             
                time.sleep(100)
                # 开始刷写
                if run_ota_tool(ip):
                    reboot_adcu(ip)
                    time.sleep(30)
                    # ip恢复为192.168.8.123
                    # 修改IP为192.168.8.12X
                    modify_adcu_IP(ip_default, ip)
                    if ExecCommand(ip, 'cat /etc/version', True) == ota_sw_str:
                        logger.info(f'------OTA to {ota_sw_str} successfully.')
                    else:
                        case_result = False
                        log_and_copy_logs(ip, ota_time, args, f'------OTA Steps OK, but sw version not {ota_sw_str} after reboot!!!')
                else:
                    case_result = False
                    log_and_copy_logs(ip, ota_time, args, f'------OTA Steps run failed!!!') 
            else:
                case_result = False
                log_and_copy_logs(ip, ota_time, args, f'file_installer not online or init NOK!!!!')      
        else:
            case_result = False
            logger.error(f'------Can not ssh to ADCU after reboot!!!')
    return case_result

@pytest.mark.parametrize("case_func, expected", [
    # (Ota_tool_robtest, True),
    # (Ota_Loop_A_B_A, True),
    
    (Ota_Loop_X_A_A, True)

    # 异常用例
    # 升级过程中退出，再次升级
    # 升级过程中kill file_install进程
    # 升级过程中掉电
    # (Ota_power_off, True)
    # 升级过程中某个目录打满
    # 升级过程中CPU过高
    
])

def test_ota(case_func, expected):
    print()
    assert case_func() == expected