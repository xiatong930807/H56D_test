# @Created at: 2025/02/08 11:04:25
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here

import time
from datetime import datetime, timezone, timedelta
import paramiko
import paramiko.client
from scp import SCPClient
import json
from ping3 import ping
import re
import os
import inspect
from scripts.init_logger import Logger
from conftest import args
import numpy as np

logger = Logger(__name__).get_log()
time_count = time.time()

def progress(filename, size, sent):
    global time_count
    if time.time() - time_count > 0.2:
        logger.info("%s\'s progress: %.2f%%" % (filename, float(sent)/float(size)*100))
        time_count = time.time()
        
trash_info = [
    '* Documentation:',
    '* Management: ',
    '* Support: ',
    'This system has been minimized',
    'not required on a system',
    'To restore this content',
    'Last login:',
    'Ubuntu',
    'the exact distribution terms',
    'individual files',
    'Ubuntu',
    'applicable law'
]


def remove_color(line):
    line_removed_color = re.sub(r'\x1b\[([0-9,A-Z]{1,2}(;[0-9]{1,2})?)?[m|K]?', '', line)
    return line_removed_color


def unique_list(lst):
    """去除列表重复项

    Args:
        lst (list): 列表

    Returns:
        lst_unique: 去除重复项后的列表
    """
    lst_unique = []
    for el in lst:
        if lst_unique.count(el) < 1:
            lst_unique.append(el)
    return lst_unique


def time_stamp(stdin):
    """字符串增加时间戳

    Args:
        stdin (str): 输入字符串

    Returns:
        输出: 时间戳: 字符串]
    """
    now = datetime.datetime.now().strftime("%H:%M:%S.%f")
    return f'{now}: {stdin}'


def init_ssh(core_str):
    """在指定核心上初始化一个ssh端口

    Args:
        core_str (str): master_1000/slave_1000/master_100/slave_100

    Returns:
        client: ssh端口
    """
    with open(args['ssh_config']) as path_file:
        config_data = json.load(path_file)
    paramiko.util.log_to_file('paramiko.log')
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=config_data[core_str]['ip'],
            port=config_data[core_str]['port'],
            username=config_data[core_str]['username'],
            password=config_data[core_str]['password'],
            timeout=5,
        )
        
        return client
    except Exception:
        return None


def init_shell(client):
    try:
        return client.invoke_shell()
    except Exception:
        return None


def init_scp(client):
    try:
        global time_count
        time_count = time.time()
        return SCPClient(client.get_transport(), socket_timeout=30,progress=progress,)
    except Exception:
        return None


def close_ssh(client):
    """关闭ssh端口

    Args:
        client (SSHClient): 需要关闭的ssh client端口

    Returns:
        bool: True/False
    """
    try:
        client.close()
        return True
    except Exception:
        return False


def SshShell(core_str, cmd_lst, check_keywords=None):
    try: 
        client = init_ssh(core_str)
        shell = init_shell(client)
        
        # 显式禁用 cresize
        shell.send('unalias cresize 2>/dev/null; unset PROMPT_COMMAND\n')  # 禁用别名和 PROMPT_COMMAND
        time.sleep(0.5)
        shell.recv(4096)  # 清空缓冲区
        
        # 修改 PROMPT 配置
        shell.send('export PS1="\\u@\\h:\\w\\$ "\n')  # 简化 PROMPT
        time.sleep(0.5)
        shell.recv(4096)

        # === 新增部分：切换到 root 用户 ===
        # 发送 su 命令
        shell.send('su\n')
        time.sleep(0.5)

        # 等待密码提示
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

        if not password_prompt:
            logger.error("Password prompt not received")
            return False
        # === 新增部分结束 ===

        # 切换到 root 后重新设置 PROMPT
        shell.send('export PS1="\\u@\\h:\\w# "\n')  # root 用户使用 # 提示符
        time.sleep(0.5)
        shell.recv(4096)
        
        for row in cmd_lst:
            
            shell.send(row + '\n')
            # print(f'cmd: {time_stamp(row)}')
            
            logger.info(f'---cmd: {row}')
            log_flag = True
            line_ended_last = True
            line_end_tmp = ''
            while log_flag:
                time.sleep(0.1)
                
                recv = shell.recv(4096).decode('utf8', 'ignore')
                # recv = shell.recv(512).decode('gbk', 'ignore')
                # print(f"Raw received: {repr(recv)}",)  # 关键调试：显示原始含转义字符的内容
                
                # 修改行结束判断，root 用户使用 # 提示符
                line_ended = bool(recv.endswith('# ') or recv.endswith('\r\n'))
                if not line_ended_last:
                    # 本次以回车结尾，拼接上次最后一行，后直接输出
                    recv = line_end_tmp + recv
                # 上次回车结尾
                recv_list = recv.split('\r\n')
                recv_unique = unique_list(recv_list)
                if line_ended:
                    # 本次回车结尾，直接输出
                    for recv_row in recv_unique:
                        notcmd = not recv_row.startswith(row)
                        if recv_row and notcmd:
                            # print(time_stamp(recv_row))
                            recv_row_remove_color = remove_color(recv_row)
                            if not any(keyword in recv_row_remove_color for keyword in trash_info):
                                logger.info(recv_row_remove_color)
                            # print(repr(time_stamp(recv_row)))
                            if (check_keywords is not None) and (check_keywords in recv_row_remove_color):
                                # print(f'{check_keywords} found!!!')
                                logger.info(f'{check_keywords} found!!!')
                                return True
                            if recv_row_remove_color.endswith('# '):
                                log_flag = False
                else:
                    # 本次不以回车结尾，将最后一行存入缓存
                    for i in range(len(recv_unique) - 1):
                        notcmd = not recv_unique[i].startswith(row)
                        if recv_unique[i] and notcmd:
                            # print(time_stamp(recv_unique[i]))
                            recv_unique_remove_color = remove_color(recv_unique[i])
                            if not any(keyword in recv_unique_remove_color for keyword in trash_info):
                                logger.info(recv_unique_remove_color)
                            # print(repr(time_stamp(recv_unique[i])))
                            if (check_keywords is not None) and (check_keywords in recv_unique_remove_color):
                                # print(f'{check_keywords} found!!!')
                                logger.info(f'{check_keywords} found!!!')
                                return True

                            if recv_unique_remove_color.endswith('# '):
                                log_flag = False
                    line_end_tmp = recv_unique[-1]
                line_ended_last = line_ended

        shell.close()
        close_ssh(client)
        return False
    except Exception as e:
        logger.error(f"Error in SshShell: {str(e)}")
        return False


def SshScp(core_str, transport_list):
    """ssh scp 批量传输文件或文件夹

    Args:
        core_str (core_str): master_100/slave_100/master_1000/slave_1000
        transport_list (list): 文件传输列表[[文件位置,目标位置,传送方向(push/pull)]]
    """
    for item in transport_list:
        for i in range(3):
            try:
                client = init_ssh(core_str)
                transport = init_scp(client)

                if item[2] == 'push':
                    transport.put(item[0], item[1], recursive=True)
                    file = item[0].split('\\')
                    # print(time_stamp(f'{file[-1]} push completed!'))
                    logger.info(f'---{file[-1]} push completed!')
                if item[2] == 'pull':
                    transport.get(item[0], item[1], recursive=True)
                    file = item[0].split('/')
                    # print(time_stamp(f'{file[-1]} pull completed!'))
                    logger.info(f'---{file[-1]} pull completed!')

                transport.close()
                close_ssh(client)
                break
            except Exception as e:
                print(e)

def ExecCommand(core_str, cmd, stdout_flag=True, retry=10, su_flag=True):
    """exec command 执行命令

    Args:
        core_str (core_str): ADCU/minipc
        cmd (str): 需要执行的命令
    """
    su_command = f'su -c "{cmd}" <<EOF\nVoyah&Phigent_.J6E\nEOF\n'
    if su_flag:
        exec_command = su_command
    else:
        exec_command = cmd
    for i in range(0, retry):
        try:
            client = init_ssh(core_str)
            stdin, stdout, stderr = client.exec_command(exec_command)
            if stdout_flag:
                stdout_str = str(stdout.read(), encoding="utf-8").strip()
            else:
                stdout_str = None
            close_ssh(client)
        except Exception:
            stdout_str = None

        if stdout_str is None:
            time.sleep(2)
        else:
            break
    return stdout_str


def PingIp(core_str, timeout=300):
    """ping检查ip"""
    time_start = time.time()
    cnt = 0
    with open(args['ssh_config']) as path_file:
        config_data = json.load(path_file)
    while True:
        response = ping(config_data[core_str]['ip'])
        # if response is not None:
        if response:
            time_now = time.time()
            return (time_now - time_start)
        else:
            # print(response)
            time.sleep(1)
            time_now = time.time()
            if (time_now - time_start) > timeout:
                return False
            
def NotPingIp(core_str, timeout=300):
    """ping检查ip"""
    time_start = time.time()
    cnt = 0
    with open(args['ssh_config']) as path_file:
        config_data = json.load(path_file)
    while True:
        response = ping(config_data[core_str]['ip'])
        # if response is not None:
        if response:
            time.sleep(1)
            time_now = time.time()
            if (time_now - time_start) > timeout:
                return False
        else:
            print(response)
            time_now = time.time()
            off_line_delay = time_now - time_start
            return off_line_delay























def reboot_acu(core_str):
    reboot_info = ExecCommand(core_str, 'echo Csec@keyL7256 | sudo -S reboot -acu', True)
    logger.info(reboot_info) 

def kill_dag(core_str, mode, dag_name):
    command = r'''echo Csec@keyL7256 | sudo -S kill {} $(ps -ef | grep '{}' | grep -v grep | grep -v bash | awk '{{print $2}}')'''.format(mode, dag_name)
    SshShell(core_str, [command])

def stop_anp(core_str):
    # SshShell(core_str, ['echo Csec@keyL7256 | sudo -S bash /opt/bin/anp3 stop all'])
    SshShell(core_str, ['/opt/bin/anp3 stop all'])


def Get_acu_version(core_str):
    version_info_dict = {}
    for i in range(0,5):
        version_info = ExecCommand(core_str, 'cat /opt/integration-version.txt', True)
        if version_info is not None:
            data_lines = version_info.split("\n")

            for line in data_lines:
                key, value = line.split(maxsplit=1)
                version_info_dict[key.strip()] = value.strip().replace(' ','')

        if len(version_info_dict) != 0:
            break

    return version_info_dict

def Get_basic_sw(core_str):
    basic_sw_info = ExecCommand(core_str, 'cat /opt/jidu_output/acu_manager/version', True)
    if basic_sw_info is not None:
        data_lines = basic_sw_info.split("\n")

        for line in data_lines:
            if 'basic_software_version' in line:
                sw_version = line.split('=')[1]
            
    return sw_version

def Get_aeb_pnc_version(core_str):

    SshShell(core_str, ['acu -v > /opt/data/aeb_test/acu_v.log'])
    version_info = ExecCommand(core_str, f'cat /opt/data/aeb_test/acu_v.log | grep adas', True)
    
    if version_info is not None:
        pattern = r'v(\d+\.\d+\.\d+\.\d+)'
        match = re.search(pattern, version_info)
        if match:
            version = match.group(1)
            logger.info(f'---AEB PNC version: {version}')

    return list(map(int, version.split(".")))

def Get_mcu_version(core_str):
    SshShell(core_str, ['acu -v > /opt/data/aeb_test/acu_v.log'])
    version_info = ExecCommand(core_str, f'cat /opt/data/aeb_test/acu_v.log | grep mcu', True)
    
    if version_info is not None:
        pattern = r'v(\d+\.\d+\.\d+\.\d+)'
        match = re.search(pattern, version_info)
        if match:
            version = match.group(1)
            logger.info(f'---AEB MCU version: {version}')
    mcu_elf_version = 'ACU_onNM_' + version + '.elf'
    return mcu_elf_version

def Get_aeb_func_pnc_version(core_str):
    version = None
    aeb_func_log = args['aeb_func_shadow_log']
    # 目前日志刷新比较快
    version_info = ExecCommand(core_str, f'cat /opt/log/jidu_output/jidu_multi_application_slave/aeb_function_shadow* | grep AEBAlgorithmVersion', True)
    if version_info is not None:
        pattern = r'AEBAlgorithmVersion=(\d+\.\d+\.\d+\.\d+)'
        match = re.search(pattern, version_info)
        if match:
            version = match.group(1)
            logger.info(f'---AEB Func PNC version: {version}')
    if version:
        return list(map(int, version.split(".")))
    else:
        return None

def Get_soc_data_time(core_str):
    date_info = ExecCommand(core_str, 'date', True)
    if date_info is not None:
        pattern = r'(\d{2}:\d{2}:\d{2})'
        match = re.search(pattern, date_info)
        if match:
            version = match.group(1)
            # logger.info(f'---date: {version}')

    return version


def reboot_and_connnect(core_str):
    reboot_acu(core_str)
    time.sleep(10)
    if PingIp(core_str):
        return True
    else:
        return False
    
def clear_aeb_test_ws(core_str):
    SshShell(core_str, [
        'cd /opt/data/aeb_test/',
        'rm -rf *log', 
        'rm -rf *record'])

def stop_anp_perception(core_str):
    network = core_str.split('_')[1]
    time.sleep(5)
    SshShell(f'master_{network}', ['pkill -15 -f compute2d'])
    SshShell(f'slave_{network}', ['pkill -15 -f compute2d'])

def close_loc_podom(core_str):
    
    SshShell(core_str, [
        'cd /opt/jidu_output/aeb_fusion/dag/',
        'echo Csec@keyL7256 | sudo -S mountrw',  
        'sed -i \'s/"Localization\\/PODOM", //g\' podom.dag'])
    
def close_4vbev(core_str):
    SshShell(core_str, [
        'cd /opt/anp/launch',
        'echo Csec@keyL7256 | sudo -S mountrw',
        "sed -i 's|<dag_conf>aeb_bev\\.dag</dag_conf>|<!-- dag_conf>aeb_bev.dag</dag_conf> -->|g' orin_navigation_slave.launch"
    ])

def open_4vbev(core_str):
    SshShell(core_str, [
        'cd /opt/anp/launch',
        'echo Csec@keyL7256 | sudo -S mountrw',
        "sed -i 's|<!-- dag_conf>aeb_bev.dag</dag_conf> -->|<dag_conf>aeb_bev\\.dag</dag_conf>|g' orin_navigation_slave.launch"
    ])

def open_gaia_log(core_str):
     SshShell(core_str, [
        'cd /opt/gaia/config',
        'echo Csec@keyL7256 | sudo -S mountrw',  
        "echo Csec@keyL7256 | sudo -S sed -i 's/\"console\": false/\"console\": true/' /opt/gaia/config/gaia_logger_cfg.json",
        "sed -i 's/ADASStart: false/ADASStart: true/g' /opt/jidu_output/jidu_multi_application_slave/conf/gaia_interface_conf_aeb_fusion.yaml"])
     
def ini_orin_test_env(core_str):
    SshShell(core_str, [
        'cd /opt/anp/conf/func_switch/',
        'echo Csec@keyL7256 | sudo -S mountrw', 
        "sed -i 's/--enable_driver_time_sync=true/--enable_driver_time_sync=false/' global_func_switch.flag",
        'sudo bash /opt/bin/open_coredump.sh',
        'rm -rf /opt/data/data_upload/data/masking_ebag/*'])
    
def init_acu_env(core_str):
    network = core_str.split('_')[1]
    ini_orin_test_env(f'master_{network}')
    ini_orin_test_env(f'slave_{network}')
    close_loc_podom(core_str)
    open_gaia_log(core_str)

def check_dag_online(core_str, dag):
    if not SshShell(core_str, ["ps -ef | grep '{}' | grep -v grep".format(dag.split('.')[0])], dag):
        logger.info(f'------{dag} not online or without this dag in ACU version!')
        return False
    else:
        return True

def init_aeb_func_shadow_env(core_str):
    # Desc: when "SimulationStatus": true, no need to mock soa、radar、vehicle signals because they're set to default values in SW
    # Parameters: 
    # Returns: 
    # Raises: 
    SshShell(core_str, [
        'cd /opt/jidu_output/aeb_function_shadow',
        'echo Csec@keyL7256 | sudo -S mountrw', 
        'sudo systemctl stop appfirewall',
        '''sudo sed -i 's/"SimulationStatus": false/"SimulationStatus": true/' /opt/data/aeb_function_shadow/config/aeb_function_shadow.json''',
        'nohup bash auto_start_xcp.sh > /dev/null 2>&1 &'
        ])
    time.sleep(5)
    SshScp(core_str,[[args['aeb_link_a2l'],args['canape_path'],'pull']])

def init_aeb_func_shadow_env_v2(core_str):
    # Desc: when "SimulationStatus": false, need mock soa、radar、vehicle signals and so on 
    # Parameters: slave orin
    # Returns: 
    # Raises: 
    SshShell(core_str, [
        'cd /opt/jidu_output/aeb_function_shadow',
        'echo Csec@keyL7256 | sudo -S mountrw', 
        'sudo systemctl stop appfirewall',
        '''sudo sed -i 's/"SimulationStatus": true/"SimulationStatus": false/' /opt/data/aeb_function_shadow/config/aeb_function_shadow.json''',
        'nohup bash auto_start_xcp.sh > /dev/null 2>&1 &',
        'sudo pkill -15 -f /opt/gaia/bin/gaia_data',
        'sudo pkill -15 -f /opt/gaia/bin/gaia_diagnostic',
        'sudo pkill -15 -f aeb_function_shadow.dag',
        # run soa mock py
        ])
    time.sleep(5)
    SshScp(core_str,[[args['aeb_link_a2l'],args['canape_path'],'pull']])

def init_acu_end2end_record_play(core_str):
    clear_aeb_test_ws(core_str)
    init_aeb_func_shadow_env(core_str)
    SshShell(core_str, ['echo Csec@keyL7256 | sudo -S pkill -15 -f /opt/gaia/bin/gaia_data'])
    stop_anp_perception(core_str)

def cyber_recorder_play(ip, record_name, wait_time):
    time.sleep(wait_time)
    SshShell(ip, ['cd /opt/data/aeb_test/',
                'source /opt/anp/setup.bash',
                f'cyber_recorder play {record_name}  > /dev/null'])
    
def cyber_recorder_play_c(ip, record_name, record_channel, wait_time):
    time.sleep(wait_time)
    SshShell(ip, ['cd /opt/data/aeb_test/',
                'source /opt/anp/setup.bash',
                f'cyber_recorder play {record_name} -c {record_channel} > /dev/null'])

def cyber_channel_hz(core_str, topic, timeout):

    topic_hz_list = []
    test_log = args['slave_test_log_path']

    # print topic hz during timeout
    SshShell(core_str, [
        'cd /opt/data/aeb_test',
        f'source /opt/anp/setup.bash; nohup cyber_channel hz {topic}  > {test_log} 2>&1 &'])
    
    time.sleep(timeout)
    SshShell(core_str, ['pkill -15 -f cyber_channel'])
    
    hz_info = ExecCommand(core_str, f'cat {test_log} | grep average', True)
    if hz_info is not None:
        pattern = r'(\d+\.\d+)'
        matches = re.findall(pattern, hz_info)
        for match in matches:
            topic_hz_list.append(float(match))
    return topic_hz_list

def cyber_node_info(core_str, node_name, max_retries=10):
    # cyber_node info may fail, try 10 times
    retries = 0
    while retries < max_retries:
        node_info = ExecCommand(core_str, f'cd /opt/data/; source /opt/anp/setup.bash; cyber_node info {node_name}', True)
        list_read = []
        list_write = []
        pattern_reading = re.compile(r'\[Reading Channels\]:\s*((?:.*?\n)*?)\n\s*\[Writing Channels\]', re.DOTALL)
        pattern_writing = re.compile(r'\[Writing Channels\]:\s*(.*?)\n\n', re.DOTALL)
        # get [Reading Channels] 
        match_reading = pattern_reading.search(node_info)
        if match_reading:
            reading_channels_text = match_reading.group(1)
            list_read = [line.strip() for line in reading_channels_text.split('\n') if line.strip()]
        # get [Writing Channels] 
        match_writing = pattern_writing.search(node_info)
        if match_writing:
            writing_channels_text = match_writing.group(1)
            list_write =  [line.strip() for line in writing_channels_text.split('\n') if line.strip()]
        # 
        if list_read or list_write:
            logger.info(f"---Node info for {node_name} print OK, ({retries + 1}/{max_retries})")
            break
        retries += 1
        if retries < max_retries:
            time.sleep(2)
            logger.info(f"---Node info for {node_name} is empty, retrying... ({retries}/{max_retries})")
        if retries == max_retries:
            logger.info(f"---Failed to get node info for {node_name} after {max_retries} retries.")
            return [], []
    return list_read, list_write

def check_acu_core(core_str, dag_names):
    flag = False
    core_num = 0
    SshShell(core_str, [f'rm /opt/data/core/*.log'])
    stdout = ExecCommand(core_str, 'ls -l /opt/data/core/ |grep "^-"|wc -l')
    if stdout is not None:
        core_num = int(stdout)
        logger.info(f'core num : {core_num}\n')
        
    if core_num != 0:
        stdout = ExecCommand(core_str, 'ls -l /opt/data/core/')
        if stdout is not None:
            logger.info(f'core list: {stdout}\n')

        core_list_stdout = ExecCommand(core_str, 'ls /opt/data/core/')
        if core_list_stdout is not None:
            core_list = core_list_stdout.split('\n')
            for core in core_list:
                ExecCommand(core_str, f'cd /opt/data/core && gdb -ex "set pagination off" -ex "set logging file {core}.log" -ex "set logging on" -ex "file /opt/cybertron/bin/mainboard" -ex "core-file {core}" -ex "quit"')
                core_log_stdout = ExecCommand(core_str, f'cat /opt/data/core/{core}.log')
                logger.info(core_log_stdout)
                for dag in dag_names:
                    if dag in core_log_stdout:
                        logger.error(f'---{dag} core! core name: {core}')
                        flag = True
    return flag                   

def cal_dag_exit_delay(core_str, dag_name, test_log):
    kill_dag(core_str, '-9', dag_name)
    str_command = r'''start_time=$(date +%s.%3N); while ps -ef | grep -q [{}]{}; do sleep 0.1; done; end_time=$(date +%s.%3N); echo "Process exited at: $(date)"; echo "$end_time - $start_time" | bc > {}'''.format(dag_name[0], dag_name[1:], test_log)
    SshShell(core_str, [str_command])
    delay = float(ExecCommand(core_str, f'cat {test_log}'))
    return delay

def forward_bev_inference_frame_pb_master_slim(core_str):
    SshShell(core_str, ['cd /opt/data/aeb_test/mock',
                        'echo Csec@keyL7256 | sudo -S mountrw',
                        'source setup.bash',
                        'nohup mainboard -d dag/libaqe_camere_record.dag > /dev/null 2>&1 &'])
def shutdown_bgm():
    SshShell('BGM',['echo bgm@Axzfr778 | sudo -S init 5'], 'Connection to 169.254.19.1 closed')

def get_match_str(core_str, log_path, grep_str, pattern):
    inf_info = ExecCommand(core_str, f'cat {log_path} | grep {grep_str}', True)

    matches = re.findall(pattern, inf_info)
    if not matches:
        logger.error(f'------{pattern} match NOK')
        return
    else:
        return matches

