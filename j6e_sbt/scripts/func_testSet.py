# @Created at: 2025/02/08 11:12:52
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: test check function
# encoding=utf-8

import sys
sys.path.append('..')
from interface.ssh_script import *
from interface.relay_control import RelayController

# KL30 on/off
def reset_kl30(relay, num, timeout):

    relay.open_relay(num)
    logger.info(f"---KL30 off, relay num: {num}---")
    time.sleep(timeout)
    relay.close_relay(num)
    logger.info(f"---KL30 on, relay num: {num}---")


# KL15 on/off
def reset_kl15(relay, num, timeout):

    relay.open_relay(num)
    logger.info("---KL15 off---")
    time.sleep(timeout)
    relay.close_relay(num)
    logger.info("---KL15 on---")
    relay.close_serial()

# ECU Reboot
def reboot_adcu(ip):
    ExecCommand(ip, "reboot")
    logger.info("---ADCU Reboot---")
    time.sleep(30)

def kill_ps(ip, ps_name):
    SshShell(ip, [f'pkill -f -9 {ps_name}'])
    info = ExecCommand(ip, f'ps -ef | grep "{ps_name}" | grep -v grep | awk \'{{print $2}}\'', True)
    if info:
        return False
    else:
        return True
def kill_ps_and_return_em_pull_delay(ip, ps_name, timeout=5):
    SshShell(ip, [f'pkill -f -9 {ps_name}'])
    kill_time = time.time() 
    info = ExecCommand(ip, f'ps -ef | grep "{ps_name}" | grep -v grep | awk \'{{print $2}}\'', True)
    if info:
        logger.error(f'kill process failed: {ps_name}!!!')
    else:
        logger.info(f'kill process OK: {ps_name}')
        while True:
            info = ExecCommand(ip, f'ps -ef | grep "{ps_name}" | grep -v grep | awk \'{{print $2}}\'', True)
            
            if info:
                time_now = time.time()
                em_pull_delay = time_now - kill_time
                return True
            else:
                # print(response)
                time.sleep(0.2)
                time_now = time.time()
                if (time_now - kill_time) > timeout:
                    return False




# close timesync
# nohup bash /app/phigent/timesync/start_timesync.sh >/dev/null 2>&1 &
# 刷写完成后执行一次
def close_timesync(ip):
    SshShell(ip, [
    # "sed -i 's/while true/while false/g' /app/phigent/timesync/pg_app_run.sh",
    'sed -i "/^#nohup bash \/app\/phigent\/timesync\/start_timesync.sh >\/dev\/null 2>&1 &/! \
    s/^nohup bash \/app\/phigent\/timesync\/start_timesync.sh >\/dev\/null 2>&1 &/#&/" /app/init.sh'
    ])

# 台架无camera，需要修改percep配置
# 刷写完成后执行一次
def close_cam_capture(ip):
    # 如果没有配过
    if not SshShell(ip, ["cat /app/phigent/em-config/etc/perception/execution_manifest.json | grep pg_perception"], 'pg_perception_image_proxy_mode'):
        SshShell(ip, [
        "sed -i '/\"arguments\": \[/{:a;N;/\]/!ba;s/--flagfile=\.\/config\/perception_gflags_vio_j6e\.conf\"/&,\\\n                \"--pg_perception_image_proxy_mode=9\",\\\n                \"--perception_camera_capture_drop_method=2\/3\"/}' /app/phigent/em-config/etc/perception/execution_manifest.json"])

# modify SOC date time 
# 每次上电均需执行
def modify_datetime(ip):
    # 获取当前的 UTC 时间
    utc_now = datetime.now(timezone.utc)
    
    # 定义东八区的时区偏移量（UTC+8）
    east_eight_offset = timedelta(hours=8)

    # 将 UTC 时间转换为东八区时间
    east_eight_time = utc_now + east_eight_offset
    # 若要格式化输出
    formatted_utc_now = east_eight_time.strftime("%Y-%m-%d %H:%M:%S")
    SshShell(ip, [f'date -s "{formatted_utc_now}"'])

def modify_em_log_level(ip):
    shell_command = "sed -i'' -e 's/\"LOG_level\": \"warn\",/\"LOG_level\": \"info\",/' -e 's/\"LOG_simple_file\": false,/\"LOG_simple_file\": true,/' /app/phigent/psd-release/em-daemon/config/em_daemon_log_conf.json"
    SshShell(ip, [shell_command])

def modify_adcu_IP(ini_ip, dest_ip):
    # 修改ADCU IP
    with open(args['ssh_config']) as path_file:
        config_data = json.load(path_file)
    old_ip = config_data[ini_ip]['ip']
    new_ip = config_data[dest_ip]['ip']
    SshShell(ini_ip, [f"sed -i 's/{old_ip}/{new_ip}/' /app/init.sh"])
    reboot_adcu(ini_ip)

def clear_app_log(ip):
    app_log_dir = ExecCommand(ip, f"readlink -f /log/phigent/app/", True) 
    SshShell(ip, [f'rm -rf /log/*',
                  f'rm -rf {app_log_dir}'])

def download_app_log(ip, new_name):
    # 下载log
    # app log链接目录
    app_log_dir = ExecCommand(ip, f"readlink -f /log/phigent/app/", True) 
    ExecCommand(ip, f"tar -czvf /log_{new_name}.tar.gz /log/", True) 
    # ExecCommand(ip, f"tar -czvf /log_app_{new_name}.tar.gz /ld_data/phigent/app", True) 
    # SshShell(ip, [f'tar -czvf /log_{new_name}.tar.gz /log/',
    #               f'tar -czvf /log_app_{new_name}.tar.gz /ld_data/phigent/app'])
    # SshScp(ip, [[f'/log_{new_name}.tar.gz', args['test_version_data'], 'pull'],
    #             [f'/log_app_{new_name}.tar.gz', args['test_version_data'], 'pull']])
    # SshShell(ip, [f'rm /log_{new_name}.tar.gz',
    #               f'rm /log_app_{new_name}.tar.gz'])
    SshScp(ip, [[f'/log_{new_name}.tar.gz', args['test_version_data'], 'pull']])
    SshShell(ip, [f'rm /log_{new_name}.tar.gz'])

def modify_file_name(input_name, output_name):
    if os.path.exists(output_name):
        os.remove(output_name)
    os.rename(input_name, output_name)   

def run_ota_tool(ip):
    # 进入python env虚拟环境
    # 存在GetUpdateMode...Update mode is entering or exiting
    # SshShell(ip, ['source /ld_data/wuyipeng/venv/bin/activate',
    #             'python3 /ld_data/wuyipeng/run_ota.py'])
    
    SshShell(ip, ['bash /ld_data/wuyipeng/run_ota.sh /ld_data/wuyipeng/ota.log'])
    if SshShell(ip, ['grep --text "success" /ld_data/wuyipeng/ota.log'], 'update all success'):
        logger.info(f'------OTA Steps run OK.')
        return True
    else:
        logger.error(f'------OTA Steps run NOK!!!.')
        return False

def run_ota_tool_A(ip):
    # 进入python env虚拟环境
    # 存在GetUpdateMode...Update mode is entering or exiting
    # SshShell(ip, ['source /ld_data/wuyipeng/venv/bin/activate',
    #             'python3 /ld_data/wuyipeng/run_ota.py'])
    
    SshShell(ip, ['bash /map/wuyipeng/run_ota.sh /map/wuyipeng/ota.log'])
    if SshShell(ip, ['grep --text "success" /map/wuyipeng/ota.log'], 'update all success'):
        logger.info(f'------OTA Steps run OK.')
        return True
    else:
        logger.error(f'------OTA Steps run NOK!!!.')
        return False
    














    