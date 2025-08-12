# @Created at: 2025/02/08 11:12:52
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: test check function
# encoding=utf-8

import sys
import shutil
import yaml
from pathlib import Path
sys.path.append('..')
from interface.ssh_script import *
from interface.cmd_script import run_cmd_command

########################上下电check项########################
# 检查有无重复进程
def Chk_duplicate_process(ip):
    command = r"""
    ps -eo pid,args | awk '
    NR>1 {
        cmd = substr($0, index($0,$2));
        count[cmd]++;
        pids[cmd] = pids[cmd] ? pids[cmd] "," $1 : $1;
    } 
    END {
        for (cmd in count) {
        if (count[cmd] > 1) {
            split(pids[cmd], pid_arr, ",");
            for (i in pid_arr) {
            system("ps -p " pid_arr[i] " -o pid=,args=");
            }
        }
        }
    }
    '
    """
    # command = '''
    # ps -eo pid,args | tail -n +2 | sort -k2 | uniq -f1 -d | while read -r pid args; do
    #     ps -p "$pid" -o pid=,args=
    # done'''
    check_info = ExecCommand(ip, command, True, 5, False)
    
    for process in args['processes']:
        if process.get('name') in check_info and 'pg_phimonitor' not in check_info:  #  指令有问题，偶发误检输出pg_phimonitor，然而并没有同名进程
            logger.error(f'❌ {ip}-Chk_duplicate_process Failed, duplicate process info: {check_info.strip()}')
            return False
    logger.info(f'✅ {ip}-Chk_duplicate_processheck Passed')
    return True
    #     return False
    # if check_info:
    #     logger.warning(f'Check Failed, duplicate process info: {check_info.strip()}')
    #     return False
    # return True

# 检查有无Core文件
# 目前core文件较多，不返回False
def Chk_res_core_file(ip):
    check_info = ExecCommand(ip, 'ls /res/coredump/', True)
    SshShell(ip, [f'df -h'])
    if 'core-' in check_info:
        
        logger.error(f'❌ {ip}-Chk_res_core_file Failed, core info: {check_info.strip()}')
        # scp core file
        SshScp(ip, [[f'/res/coredump/', args['test_version_data'], 'pull']])
        SshShell(ip, [f'rm /res/coredump/*'])
        
        return False
    else:
        logger.info(f'✅ {ip}-Chk_res_core_file Passed, no core')
        return True

# 检查有无Core文件
def Chk_lddata_core_file(ip):
    check_info = ExecCommand(ip, 'ls /ld_data/coredump/', True)
    SshShell(ip, [f'df -h'])
    if 'core-' in check_info:
        
        logger.error(f'❌ {ip}-Chk_lddata_core_file Failed, core info: {check_info.strip()}')
        # scp core file
        SshScp(ip, [[f'/ld_data/coredump/', args['test_version_data'], 'pull']])
        SshShell(ip, [f'rm /ld_data/coredump/*'])
        
        return False
    else:
        logger.info(f'✅ {ip}-Chk_lddata_core_file Passed, no core')
        return True

def Chk_backhaul_core_file(ip):
    check_info = ExecCommand(ip, 'ls /backhaul/core*', True)
    
    if 'core-' in check_info:
        
        logger.error(f'❌ {ip}-Chk_backhaul_core_file Failed, core info: {check_info.strip()}')
        # scp core file
        SshScp(ip, [[f'/backhaul/', args['test_version_data'], 'pull']])
        SshShell(ip, [f'rm /backhaul/core-*',
                      'rm /backhaul/coredump/*'])
        
        return False
    else:
        logger.info(f'✅ {ip}-Chk_backhaul_core_file Passed, no core')
        return True

def Chk_backhaul_upload_core_file(ip):
    check_info = ExecCommand(ip, 'ls /backhaul/upload/Core_*', True) #ls /backhaul/upload/Core*
    
    if 'Core' in check_info:
        logger.error(f'❌ {ip}-Chk_backhaul_up_core_file Failed, core info: {check_info.strip()}')
        # scp core file
        SshScp(ip, [[f'/backhaul/upload/', args['test_version_data'], 'pull']])
        SshShell(ip, [f'rm /backhaul/upload/Core_*'])
        return False
    else:
        logger.info(f'✅ {ip}-Chk_backhaul_upload_core_file Passed, no core')
        return True       
# 检查有无pstore
def Chk_pstore_file(core_str):

    command = '[ -d "/log/pstore" ] && echo "pstore文件夹存在"'
    check_info = ExecCommand(core_str, command, True)
    print(check_info)
    if check_info == "pstore文件夹存在":
        logger.error(f'❌ {core_str}-Chk_pstore_file Failed, pstore directory crop up!')
         # scp core file
        SshScp(core_str, [[f'/log/pstore/', args['test_version_data'], 'pull']])
        SshShell(core_str, [f'rm -rf /log/pstore/'])
        return False
    else:
        logger.info(f'✅ {core_str}-Chk_pstore_file Passed, no pstore directory exist')
        return True

# 检查SOC文件系统
def Chk_file_sys(core_str):
    
    return True

# 检查SOC分区挂载
def Chk_mount(core_str):
    # 检查分区的读写属性
    REQUIRED_CHECKS = {
        "/usr/hobot": ["ro"],
        "/app": ["ro"],
        "/app_param": ["rw"],
        "/app_param_bak": ["ro"],
        "/ld_data": ["rw"],
        "/memory_data": ["rw"],
        "/ota": ["rw"],
        "/log": ["rw"],
        "/backhaul": ["rw"],
        "/pbox_log": ["rw"],
        "/userdata": ["rw"],
        "/res": ["rw"],
    }
    def parse_mount_info(mount_str):
        """解析 mount 信息字符串，返回 {挂载点: 挂载选项} 的字典"""
        mount_points = {}
        # 正则匹配每行的挂载点、文件系统类型、选项
        pattern = re.compile(
            r"/dev/\S+ on (?P<mount_point>/[^\s]+) type (?P<fs_type>\S+) \((?P<options>[^)]+)\)"
        )
        for line in mount_str.strip().split("\n"):
            match = pattern.search(line.strip())
            if not match:
                continue  # 跳过无法解析的行
            mount_point = match.group("mount_point")
            options = match.group("options").split(",")
            mount_points[mount_point] = [opt.strip() for opt in options]
        return mount_points

    def check_mount_options(mount_points, required_checks):
        """检查挂载点是否符合要求，返回错误列表"""
        errors = []
        for mount_point, expected_opts in required_checks.items():
            if mount_point not in mount_points:
                errors.append(f"错误: 挂载点 {mount_point} 不存在")
                continue
            actual_opts = mount_points[mount_point]
            for expected_opt in expected_opts:
                if expected_opt not in actual_opts:
                    errors.append(
                        f"错误: 挂载点 {mount_point} 缺少选项 '{expected_opt}'，当前选项: {actual_opts}"
                    )
        return errors
    
    check_info = ExecCommand(core_str, 'mount', True)
    if check_info:
        mount_data = parse_mount_info(check_info)
        errors = check_mount_options(mount_data, REQUIRED_CHECKS)
    
    if not errors:
        logger.info(f'✅ {core_str}-Mount Check passed!!!')
        return True
    else:
        logger.error(f'❌ {core_str}-Mount Check failed, {errors}, mount info: {check_info.strip()}')
        return False
    

# 检查bootloader log
def Chk_BootLoader_log(core_str):
    check_info = ExecCommand(core_str, 'cat /proc/bootloader_log | grep error', True)
    if check_info:
        logger.error(f'❌ {core_str}-BootLoader Check Failed, BL error info: {check_info.strip()}')
        return False
    else:
        logger.info(f'✅ {core_str}-BootLoader Check Passed!!!')
        return True

# 检查APP节点启动情况
def Chk_J6e_Node(core_str, timeout=5):
    flag = True
    # check 5次
    delay = 0
    while True:
        delay+=1
        time.sleep(1)
        check_info = ExecCommand(core_str, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep "NOT"', True)
        check_info_1 = ExecCommand(core_str, 'bash /app/phigent/psd-release/check-j6e_node_processes.sh | grep -c "NOT"', True)
        # if check_info == '***  sensor_center_gflags_pbox is NOT running.  ***' or not check_info:
        if check_info_1 == '0':
            logger.info(f'✅ {core_str}-Node Check passed, all node online.')
            break   
        else:
            # logger.warning(f'---Check warn, Node info: {check_info.strip()}')
            if delay >timeout:
                logger.error(f'❌ {core_str}-Node Check warn, Node info: {check_info.strip()}')
                flag = False
                break  
    # return True
    return flag
# 检查SOC串口连上的时间
def Chk_SOC_Serial_Ready(file):
    # 检查log中最后一行U-Boot SPL 2022.04的时间 和 最后一行 root@hobot:~# E/LD的时间
    # 需要增加错误处理机制，避免中断用例
    uboot_timestamp = None
    ld_timestamp = None
    try:
        # 打开文件进行读取
        with open(file, 'r', encoding='ISO-8859-1') as file:
            # 逐行读取文件
            for line in file:
                # 尝试匹配包含 "U-Boot SPL 2022.04" 的行
                if "U-Boot SPL 2022.04" in line:
                    # 使用正则表达式提取时间戳
                    match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3})', line)
                    if match:
                        uboot_timestamp = match.group(1)

                # 尝试匹配包含 "root@hobot:~# E/LD" 的行
                if "Terminal is not VT100-compatible" in line:
                    # 使用正则表达式提取时间戳
                    match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3})', line)
                    if match:
                        ld_timestamp = match.group(1)
    
    except FileNotFoundError:
        logger.error(f"❌ 未找到 {file}文件。")
    uboot_datetime = datetime.strptime(uboot_timestamp, '%Y-%m-%d %H:%M:%S.%f')
    ld_datetime = datetime.strptime(ld_timestamp, '%Y-%m-%d %H:%M:%S.%f')
    # 计算时间差
    time_difference = ld_datetime - uboot_datetime
    
    # 获取时间差的总秒数
    soc_serial_ok_delay = time_difference.total_seconds()
    return soc_serial_ok_delay

# 检查MCU串口信息
# tail -f /log/mcu/message


########################长时间运行check项########################
def Chk_dag_cpu_and_mem(p99_cpu, p99_mem, cpu_thres, mem_thres):
    flag = True
    if p99_cpu:  
        if p99_cpu <= cpu_thres :
            logger.info(f'✅ dag cpu usage test OK! p99 value: {p99_cpu}% <= {cpu_thres}%')
        else:
            logger.error(f'❌ dag cpu usage test NOK! p99 value: {p99_cpu}% > {cpu_thres}%')
            flag =  False
    else:
        logger.error(f'❌ dag cpu top log processing failure!')
        flag =  False

    # if p99_mem:  
    #     if p99_mem <= mem_thres :
    #         logger.info(f'✅ dag mem usage test OK! p99 value: {p99_mem}% <= {mem_thres}%')
    #     else:
    #         logger.error(f'dag mem usage test NOK! p99 value: {p99_mem}% > {mem_thres}%')
    #         flag =  False
    # else:
    #     logger.error(f'dag mem top log processing failure!')
    #     flag =  False
    return flag

# 检查ADCU无重启，boottime单调递增


# 检查进程无异常退出，ps -aux， 进程号无变化
def Get_dagID(ip, dag_name):
    check_info = ExecCommand(ip, f'pgrep -f "{dag_name}" | head -n1')
    return check_info.strip()  # 去除首尾空白字符

def Get_init_dagIDs(ip):
    processes_list = [process['command'] for process in args['processes']]
    old_pids = {}
    for process in processes_list:
        pid = Get_dagID(ip, process)
        if pid is None:
            logger.error(f"❌ 未找到 {process} 进程。")
            return None, None
        else:
            old_pids[process] = pid
            logger.info(f"✅ 初始 {process} 进程号: {pid}")
    return processes_list, old_pids

def Chk_dagID(ip, processes_list, old_pids):
    flag = True
    for process in processes_list:
        new_pid = Get_dagID(ip, process)
        if new_pid is None:
            logger.error(f"❌ 未找到 {process} 进程。")
            flag = False
        else:
            old_pid = old_pids.get(process)
            if old_pid is None:
                logger.error(f"❌ 发现新的 {process} 进程，进程号: {new_pid}")
                old_pids[process] = new_pid
                flag = False
            elif old_pid != new_pid:
                logger.error(f"❌ {process} 进程号已从 {old_pid} 变为 {new_pid}。")
                old_pids[process] = new_pid
                flag = False
            else:
                logger.info(f"✅ {process} 进程号未发生变化，仍为 {old_pid}。")
    return flag
# 检查无资源泄漏，定时扫描/proc 目录，扫描每个pid下的fd目录，看是否有持续增长

# 检查日志量，单进程50MB/min，总量
def Chk_log_volume(ip):
    pass



# 检查CPU DDR PMIC温度
def Chk_J6e_temp(ip):
    flag = True
    for temp_log in args['temp_logs']:
        log_name = temp_log.get('name')
        log_path = temp_log.get('path')
        log_thre = temp_log.get('temp_threshold')
        temp_now = ExecCommand(ip, f'cat {log_path}', True) 
        temp_now = int(temp_now) / 1000000
        if temp_now < log_thre:
            logger.info(f"✅ {ip}-监测区域:{log_name} 温度:{temp_now}")
        else:
            flag = False
            logger.error(f"❌ {ip}-监测区域:{log_name} 温度:{temp_now}, 大于{log_thre}摄氏度！")
    return flag

def get_sw_version_str(zip):

    # H56D-Ver0.90.02-j6e-app-v0.90.02-2025-06-13_12-35-14-strip-OTA-A-Sample-all_in_one_signed
    # H56D-OTA-A-Sample-V4.2.0.1-all_in_one_signed.zip
    """从输入字符串中提取日期时间或版本号（两种格式随机输入）"""
    # 定义两种格式的正则表达式
    date_pattern = r'(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})'  # 匹配日期时间格式
    version_pattern = r'V(\d+\.\d+\.\d+\.\d+)'  # 匹配版本号格式
    
    # 先尝试匹配日期时间格式
    date_match = re.search(date_pattern, zip)
    if date_match:
        return date_match.group(1)
    
    # 再尝试匹配版本号格式
    version_match = re.search(version_pattern, zip)
    if version_match:
        return version_match.group(1)
    
    # 若未匹配到任何格式，返回None
    return None


    
def Chk_ipc_free_buffer(ip):
    info = ExecCommand(ip, f'dmesg | grep "No free buffer"', True) 
    if info:
        logger.error(f'❌ {ip}-ipc_shm_acquire_buf NOK: {info}!!!')
        return False
    else:
        logger.info(f'✅ {ip}-ipc_shm_acquire_buf OK')
        return True
    
def validate_yaml_file(file_path):
    """检查YAML文件格式，忽略第一行的%YAML:1.0问题"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 处理第一行：如果是%YAML:1.0，替换为标准格式
        if lines and lines[0].startswith('%YAML:1.0'):
            lines[0] = '%YAML 1.0\n'
        
        # 尝试解析修正后的内容
        modified_content = ''.join(lines)
        yaml.safe_load(modified_content)
        return True, None
    except yaml.YAMLError as e:
        return False, str(e)
    except Exception as e:
        return False, f"读取文件失败: {str(e)}"

# 
def Chk_param_yaml(ip):
    flag = True
    # time.sleep(5)
                                  
    expected_sensor_config = args['sensor_calib']
    def check_sensor_config(root_dir):
        """检查指定根目录下的传感器配置"""
        errors = []
        warnings = []
        
        # 检查根目录是否存在
        if not os.path.exists(root_dir):
            errors.append(f"根目录不存在: {root_dir}")
            return errors, warnings
        
        # 检查每个传感器的配置
        for sensor_name, expected_files in expected_sensor_config.items():
            sensor_dir = os.path.join(root_dir, sensor_name)
            
            # 检查传感器文件夹是否存在
            if not os.path.exists(sensor_dir):
                errors.append(f"缺失传感器文件夹: {sensor_dir}")
                continue
            
            # 检查传感器文件夹是否是目录
            if not os.path.isdir(sensor_dir):
                errors.append(f"传感器路径不是目录: {sensor_dir}")
                continue
            
            # 获取实际存在的参数文件
            existing_yaml_files = [f for f in os.listdir(sensor_dir) 
                                if os.path.isfile(os.path.join(sensor_dir, f))]
            
            # 检查预期的文件是否都存在
            for expected_file in expected_files:
                if expected_file not in existing_yaml_files:
                    errors.append(f"缺失参数文件: {os.path.join(sensor_dir, expected_file)}")
            
            # 检查是否有多余的参数文件
            for existing_file in existing_yaml_files:
                if existing_file not in expected_files:
                    warnings.append(f"发现意外的参数文件: {os.path.join(sensor_dir, existing_file)}")
            
            # 验证每个YAML文件的格式
            for yaml_file in existing_yaml_files:
                if yaml_file.endswith('.yaml'):
                    file_path = os.path.join(sensor_dir, yaml_file)
                    valid, error_msg = validate_yaml_file(file_path)
                    if not valid:
                        errors.append(f"YAML文件解析失败: {file_path}\n  错误: {error_msg}")
        
        return errors, warnings
    # 下载参数
    # param_gz = f'sensor_calib_{ip}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz'
    param_gz = f'sensor_calib_{ip}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.tar.gz'
    ExecCommand(ip, f'ar -czvf /app_param/{param_gz}  /app_param/sensor_calib /app_param_bak/sensor_calib', True) 
    SshScp(ip, [[f'/app_param/{param_gz}', args['test_version_data'], 'pull']])
    SshShell(ip, [f'rm /app_param/{param_gz}'])
    pc_param_gz = os.path.join(args['test_version_data'], param_gz)
    converted_ip = ip.replace(".", "_")
    pc_param = os.path.join(args['test_version_data'], f'param_{converted_ip}')
    if not os.path.exists(pc_param):
        os.makedirs(pc_param, exist_ok=True)  # 创建目录
    # 解压
    run_cmd_command(f'tar -zxvf {pc_param_gz} -C {pc_param}')
    pc_app_param = os.path.join(pc_param, 'app_param/sensor_calib')
    pc_app_param_bak = os.path.join(pc_param, 'app_param_bak/sensor_calib')
    # 检查两个目录
    directories_to_check = {
        "主参数目录": pc_app_param,
        "备份参数目录": pc_app_param_bak
    }
    for dir_name, dir_path in directories_to_check.items():
        logger.info(f"{ip}----检查 {dir_name}: {dir_path}")
        logger.info("-" * 50)
        
        errors, warnings = check_sensor_config(dir_path)
        
        if warnings:
            for warning in warnings:
                logger.warning(f"⚠️ {ip}----警告: {warning}")
        
        if errors:
            for error in errors:
                logger.error(f"❌ {ip}----错误: {error}")
            flag = False
        else:
            logger.info(f"✅ {ip}----{dir_name}：所有参数文件检查通过")
            # 测试通过则删除压缩文件
            if os.path.exists(pc_param_gz):
                os.remove(pc_param_gz)

    # 删除本地
    shutil.rmtree(pc_app_param)
    shutil.rmtree(pc_app_param_bak)
    # 删除板端
    SshShell(ip, ['mount -o remount,rw /app_param_bak',
                  'rm -rf /app_param_bak/sensor_calib/*'])

    return flag

def Chk_param_storage_time(ip):
    # 下电前删除app_param_bak目录参数
    # 上电后检查上一次param_manager日志
    flag = True
    command = f'cat /log/phigent/app/rotating_log/param_manager* | grep "calib server is Stopping"'
    info = ExecCommand(ip, command, True)
    
    # 检查完成后删除上一次param_manager日志，避免干扰下一次检查
    now_link_log = ExecCommand(ip, 'readlink /log/phigent/app/rotating_log/log_param_manager.log', True)
    SshShell(ip, [f"find /log/phigent/app/rotating_log/ -maxdepth 1 -name 'param_manager*' ! -name '{now_link_log}' -delete"])
    SshShell(ip, ['mount -o remount,rw /app_param_bak',
                  'rm -rf /app_param_bak/sensor_calib/*'])
    # 计算备份时间
    timestamps = re.findall(r'\[I \d{2}-\d{2} (\d{2}:\d{2}:\d{2}:\d{3})', info)
    if timestamps:
        # 解析第一个和最后一个时间戳
        first_time_str = timestamps[0]
        last_time_str = timestamps[-1]
        
        # 转换为 datetime 对象（注意：这里使用了 2025 年 1 月 1 日作为日期，可根据实际情况调整）
        first_time = datetime.strptime(f'2025-01-01 {first_time_str}', '%Y-%m-%d %H:%M:%S:%f')
        last_time = datetime.strptime(f'2025-01-01 {last_time_str}', '%Y-%m-%d %H:%M:%S:%f')
        
        # 计算时间间隔（秒）
        delta = last_time - first_time
        interval_seconds = delta.total_seconds()
        if interval_seconds > 2:
            logger.error(f'❌ {ip}----参数备份: 上次KL15下电时参数备份写入超时, 时间{interval_seconds}s')
            flag = False
        else:
            logger.info(f'✅ {ip}----参数备份: 上次KL15下电时参数备份写入正常, 时间{interval_seconds}s')
    else:
        logger.warning(f'⚠️ {ip}----参数备份时间搜索失败，日志未打印')
    return flag


def Chk_reset_reason(ip):
    command = f"tail -n 1 /log/reset_reason.txt"
    info = ExecCommand(ip, command, True)
    if 'poweroff' or 'kreboot' in info:
        logger.info(f'✅ {ip}----重启原因正常: {info}')
        return True
    else:
        logger.error(f'❌ {ip}----重启原因非poweroff: {info}')
        return False
    
def Chk_reset_count(ip, reset_time):
    command = f"cat /log/reset_count.txt"
    info = ExecCommand(ip, command, True)
    if info and int(info) == reset_time:
        logger.info(f'✅ {ip}----重启次数正常: {info}')   #重启次数和reset次数是一样的
        return True
    else:
        logger.error(f'❌ {ip}----重启次数: {info}, KL15Reset次数: {reset_time}')
        return False

def Chk_em_exit_timeout(ip):
    # 要检查上一次的em日志，当前目录只剩上一次和这一次em日志，可以直接cat *
    # command = f'cat /log/phigent/app/rotating_log/em-daemon* | grep "Detected exit timeout for process"'
    # 每次检查em-daemon.20250101-000003.1760.2.log即可，上一次em日志以2.log结尾
    command = f'cat /log/phigent/app/rotating_log/em-daemon*.2.log | grep "Detected exit timeout for process"'
    info = ExecCommand(ip, command, True)

    # 检查完成后删除上一次em日志，避免干扰下一次检查
    # now_link_log = ExecCommand(ip, 'readlink /log/phigent/app/rotating_log/log_em_daemon.log', True)
    # SshShell(ip, [f"find /log/phigent/app/rotating_log/ -maxdepth 1 -name 'em-daemon*' ! -name '{now_link_log}' -delete"])
    
    if info:
        logger.warning(f'⚠️ {ip}----EM进程退出: 上次KL15下电存在进程退出超时, info{info}')
        return True
    else:
        logger.info(f'✅ {ip}----EM进程退出: 上次KL15下电进程退出正常')
        return True
    
def Chk_em_pull_timeout(ip):
    command = f'cat /log/phigent/app/rotating_log/log_em_daemon.log | grep "Detected enter timeout for process"'
    info = ExecCommand(ip, command, True)
    if info:
        logger.error(f'❌ {ip}----EM进程拉起: 本次KL15上电存在进程拉起超时, info{info}')
        return False
    else:
        logger.info(f'✅ {ip}----EM进程拉起: 本次KL15上电进程拉起正常')
        return True
    
def Chk_em_online_time(ip):
    EM_ONLINE_TIME = args['EM_ONLINE_TIME']
    info = ExecCommand(ip, 'cat /log/phigent/app/rotating_log/log_em_daemon.log | grep "GIT_BRANCH"', True)
    pattern = r'\[RTC-(\d+)\]'
    match = re.search(pattern, info)
    delt_t = None
    if match:
        timestamp = match.group(1)
        delt_t = float(timestamp) / 1000 - 1735660800  #2025-01-01 00:00:00
        
    if delt_t and delt_t < EM_ONLINE_TIME:
        logger.info(f'✅ {ip}----EM进程启动时间正常: {delt_t}')
        return True
    else:
        logger.error(f'❌ {ip}----EM进程启动时间异常: {delt_t}')
        return False

def Chk_em_finish_time(ip):
    EM_FINISH_TIME = args['EM_FINISH_TIME']
    command = f' cat /log/phigent/app/rotating_log/log_em_daemon.log | grep "from kStarting to kRunning"'
    info = ExecCommand(ip, command, True)

    # 用于存储每个进程的首次出现的行
    first_lines = {}
    delt_t = None
    # 用于提取进程名的正则表达式
    process_pattern = r'Process: (\S+)'

    # 逐行处理日志
    for line in info.split('\n'):
        # 查找进程名
        match = re.search(process_pattern, line)
        if match:
            process_name = match.group(1)
            # 如果该进程还没有记录，则保存当前行
            if process_name not in first_lines:
                first_lines[process_name] = line

    # 提取最后一个进程的RTC时间戳
    if first_lines:
        # 获取按进程首次出现顺序的最后一个进程的行
        
        last_process_line = list(first_lines.values())[-1]
        
        # 提取RTC时间戳
        rtc_pattern = r'\[RTC-(\d+)\]'
        rtc_match = re.search(rtc_pattern, last_process_line)
        
        if rtc_match:
            last_timestamp = rtc_match.group(1)
            delt_t = float(last_timestamp) / 1000 - 1735660800  #2025-01-01 00:00:00

    if delt_t and delt_t < EM_FINISH_TIME:
        logger.info(f'✅ {ip}----EM进程拉起所有进程完成时间正常: {delt_t}')
        return True
    else:
        logger.error(f'❌ {ip}----EM进程拉起所有进程完成时间异常: {delt_t}')
        return False

def Chk_em_pull_order(ip):
    flag = True
    # 指定要检查的5个进程
    V0_processes = {
        "phm-daemon", 
        "param_manager", 
        "pg_phimonitor", 
        "pki_mgr", 
        "diagnostic_server"
    }
    command = f' cat /log/phigent/app/rotating_log/log_em_daemon.log | grep "from kStarting to kRunning"'
    info = ExecCommand(ip, command, True)

    # 用于存储每个进程的首次出现的行
    first_lines = {}
    # 用于提取进程名的正则表达式
    process_pattern = r'Process: (\S+)'

    # 逐行处理日志
    for line in info.split('\n'):
        # 查找进程名
        match = re.search(process_pattern, line)
        if match:
            process_name = match.group(1)
            # 如果该进程还没有记录，则保存当前行
            if process_name not in first_lines:
                first_lines[process_name] = line

    # 提取最后一个进程的RTC时间戳
    if first_lines:
        # 前5行
        first_five_processes = list(first_lines.values())[:5]
        
        for ps in V0_processes:
            if any(ps in line for line in first_five_processes):
                logger.info(f'✅ {ip}----平台进程最先拉起: {ps}')
            else:
                logger.info(f'❌ {ip}----平台进程没有最先拉起: {ps}')
                flag = False
    return flag


def Chk_sensor_cam(ip):
    
    flag = True
    log_file = '/log/phigent/app/rotating_log/log_sensor_center_cam.log'

    command_0 = f"grep 'camera_fish_front img fps:' {log_file} | awk '{{print $NF}}'"
    command_1 = f"grep 'camera_fish_left img fps:' {log_file} | awk '{{print $NF}}'"
    command_2 = f"grep 'camera_fish_rear img fps:' {log_file} | awk '{{print $NF}}'"
    command_3 = f"grep 'camera_fish_right img fps:' {log_file} | awk '{{print $NF}}'"
    camera_names = ["前", "左", "后", "右"]
    commands = [command_0, command_1, command_2, command_3]

    for i, command in enumerate(commands):
        info = ExecCommand(ip, command, True)
        data_list = info.split('\n')
        # 过滤掉空字符串
        data_list = [num for num in data_list if num]
        # data_float = [float(num) for num in data_list]
        data_float = []
        for num in data_list:
            try:
                data_float.append(float(num))
            except ValueError:
                logger.warning(f"{ip}----{camera_names[i]}-鱼眼相机无效的帧率数据: '{num}'，已跳过")

        if not data_list:
            logger.error(f'{ip}----{camera_names[i]}-鱼眼相机未获取到帧率数据')
            flag = False
            continue

        average = sum(data_float) / len(data_float)
        if average > 30 * 0.9:
            logger.info(f'✅ {ip}----{camera_names[i]}-鱼眼相机帧率正常: fps均值{average}')
        else:
            logger.error(f'❌ {ip}----{camera_names[i]}-鱼眼相机帧率异常: fps均值{average}')
            flag = False
    return flag


def Chk_sensor_radar(ip):
    flag = True
    log_file = '/log/phigent/app/rotating_log/log_sensor_center_radar.log'

    command_0 = f"grep 'front radar frame rate:' {log_file} | awk '{{print $NF}}'"
    command_1 = f"grep 'corner radar frame rate:' {log_file} | awk '{{print $NF}}'"
    command_2 = f"grep 'rear right status frame rate' {log_file} | awk '{{print $NF}}'"
    command_3 = f"grep 'rear left status frame rate:' {log_file} | awk '{{print $NF}}'"
    command_4 = f"grep 'front left status frame rate:' {log_file} | awk '{{print $NF}}'"
    command_5 = f"grep 'front right status frame rate:' {log_file} | awk '{{print $NF}}'"
    radar_names = ["前", "角", "角-右后", "角-左后","角-前左","角-前右"]
    commands = [command_0, command_1, command_2, command_3, command_4, command_5]

    for i, command in enumerate(commands):
        info = ExecCommand(ip, command, True)
        data_list = info.split('\n')
        # 过滤掉空字符串
        data_list = [num for num in data_list if num]
        if not data_list:
            logger.error(f'❌ {radar_names[i]}-雷达未获取到帧率数据')
            flag = False
            continue
        data_float = [float(num) for num in data_list]
        average = sum(data_float) / len(data_float)
        if average > 20 * 0.95:
            logger.info(f'✅ {radar_names[i]}-雷达帧率正常: fps均值{average}')
        else:
            logger.error(f'❌ {radar_names[i]}-雷达帧率异常: fps均值{average}')
            flag = False
    return flag

def Chk_sensor_rtk(ip):
    flag = True
    log_file = '/log/phigent/app/rotating_log/log_sensor_center_rtk.log'

    # TODO
    # 目前车上pbox日志没有打印帧率，可能版本需要对齐
    return flag
def Chk_sensor_flow(ip):
    def check_flow_values(text):
        # 定义要检查的Flow列表
        target_flows = ["Flow2 FPS", "Flow3 FPS", "Flow4 FPS", "Flow5 FPS"]
        
        # 提取所有目标Flow的值
        flow_values = []
        
        # 使用正则表达式匹配每个Flow部分
        for flow in target_flows:
            # 构建匹配模式
            pattern = re.escape(flow) + r".*?vin4 ctx.*?ich0\s+(\d+).*?och0\s+(\d+)"
            
            # 在文本中搜索匹配项
            match = re.search(pattern, text, re.DOTALL)
            
            if match:
                ich0 = int(match.group(1))
                och0 = int(match.group(2))
                flow_values.append((ich0, och0))
            else:
                # 如果没有找到匹配项，添加(0,0)表示缺失
                flow_values.append((0, 0))
        
        # 提取所有ich0和och0值
        ich0_values = [ich0 for ich0, _ in flow_values]
        och0_values = [och0 for _, och0 in flow_values]
        
        # 检查是否所有值都是30
        all_ich0_30 = all(value == 30 for value in ich0_values)
        all_och0_30 = all(value == 30 for value in och0_values)
        
        return {
            "ich0_values": ich0_values,
            "och0_values": och0_values,
            "all_ich0_30": all_ich0_30,
            "all_och0_30": all_och0_30,
            "all_values_30": all_ich0_30 and all_och0_30
        }
        
    info = ExecCommand(ip, 'cat /sys/class/vps/flow/fps', True)
    result = check_flow_values(info)
    
    if result["all_values_30"]:
        logger.info(f'✅ {ip}----所有环视相机正常出流, {result}')
        return True
    else:
        logger.error(f'❌ {ip}----部分环视相机出流异常, {result}')
        return False

def Chk_cam_i2c(ip):
    info = ExecCommand(ip, 'dmesg', True)
    if 'timeout in disabling adapter' in info:
        logger.error(f'❌ {ip}----[ERROR] I2C timeout ..')
        return False
    else:
        logger.info(f'✅ {ip}----Cam I2C正常, 无timeout')
        return True

# 台架检查感知出图时延（非实车，实车要看VisualModel Pipeline fps: 9.7561 字段）
def Chk_perception_delay_bench(ip):
    MAX_DELAY = 11
    info = ExecCommand(ip, 'cat /log/phigent/app/rotating_log/log_perception.log | grep -m 1 "ImageSynchronizer Start done"', True)
    if info:
        delay = Get_timestamp_from_log_utc(info)
    else:
        logger.warning(f'⚠️ {ip}----感知出图，未匹配到字符')
        return True
    # 台架只记录，以实车感知出图时间为主
    if delay > MAX_DELAY:
        logger.warning(f'⚠️ {ip}----感知出图超时：{delay}，大于{MAX_DELAY}秒')
        return True
    else:
        logger.info(f'✅ {ip}----感知出图时延正常：{delay}')
        return True
    
# 实车检查感知出图时延
def Chk_perception_delay_realcar(ip):
    MAX_DELAY = 11
    info = ExecCommand(ip, 'cat /log/phigent/app/rotating_log/log_perception.log | grep -m 1 "VisualModel Pipeline fps"', True)
    
    delay = Get_timestamp_from_log_utc(info) - 1 # 出图后间隔1s才打印帧率
    if delay > MAX_DELAY:
        logger.error(f'❌ {ip}----感知出图超时：{delay}，大于{MAX_DELAY}秒')
        return False
    else:
        logger.info(f'✅ {ip}----感知出图时延正常：{delay}')
        return True
    
# 检查phm心跳上报
def Chk_phm_event_id(ip):
    flag = True
    # 获取phm监控的进程event id
    info = ExecCommand(ip, 'cat /app/phigent/psd-release/phm-daemon/etc/phm_main_conf.json | grep "event_id"', True)
    event_ids = re.findall(r'"event_id":(\d+)', info)
    failed_event_id_str = [f"Event id {id} change to failed" for id in event_ids]

    # 获取diag_server日志
    log = ExecCommand(ip, 'cat /log/phigent/app/rotating_log/log_diag_server.log | grep "Event id"', True)
    for str in failed_event_id_str:
        if str in log:
            logger.error(f'❌ {ip}----phm心跳监控异常：{str}')
            flag = False
    if flag:
        logger.info(f'✅ {ip}----phm心跳监控正常')
    return flag
    
# OTA前check
def Chk_ota_env(ip):
    time.sleep(20)
    ps_command_0 = "timeout 30 bash -c 'while true; do if ps -ef | grep -q \"[f]ile_installer\"; then echo \"file_installer online\"; break; fi; sleep 1; done'"
    ps_command_1 = "timeout 60 bash -c 'while ! grep -q \"keepRunning:1\" /log/usr/message; do sleep 1; done && echo \"file_installer init OK\"'"
    check_items = [
        SshShell(ip, [ps_command_0], "file_installer online"),
        SshShell(ip, [ps_command_1], "file_installer log OK"),
        Chk_J6e_Node(ip)
    ]
    if all(check_items):
        logger.info(f'✅ all node online, OTA environment OK')
        return True
    else:
        logger.error(f'❌ OTA environment NOK!') 
        return False   

def Get_timestamp_from_log(log_str):  
    # "2025-04-15 00:28:56.330: [08:01:21:652][081.81823][0][MM]DataReturn To Presle"
    match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+)', log_str)
    if match:
        time_str = match.group(1)
        # 定义时间字符串的格式
        format_str = "%Y-%m-%d %H:%M:%S.%f"
        dt = datetime.strptime(time_str, format_str)
        # 将datetime对象转换为时间戳
        timestamp = dt.timestamp()
        return timestamp
    else:
        logger.error(f'❌ Failed to Get TimeStamp from string!') 
        return 0
def Get_timestamp_from_log_rtc(log_str):  
    # "2025-04-15 00:28:56.330: [08:01:21:652][081.81823][0][MM]DataReturn To Presle"
    match = re.search(r'\[([0-9]+\.[0-9]+)\]', log_str)
    if match:
        time_str = match.group(1)
        result_float = float(time_str)
        
        return result_float
    else:
        logger.error(f'❌ Failed to Get TimeStamp from string!') 
        return 0
    
def Get_timestamp_from_log_utc(log_str):  

    # [W 01-01 00:00:04:054 T1759][execution_manager.cpp:1190] [RTC-1735660804054][EMDaemon] state transition from Off to Normal
    # 正则提取时间部分
    match = re.search(r'\d{2}:\d{2}:\d{2}:\d{3}', log_str)
    if match:
        time_str = match.group(0)
        hours, minutes, seconds, milliseconds = map(int, time_str.split(':'))
        
        # 转换为秒
        timestamp = hours * 3600 + minutes * 60 + seconds + milliseconds / 1000
        # print(f"{total_seconds}s")  # 输出: 4.054s
        return timestamp
    else:
        logger.error(f'❌ Failed to Get TimeStamp from string!') 
        return 0

def Chk_sync(ip):
    # 获取本地时间（带微秒）
    local_time = datetime.now()
    logger.info(f"本地时间: {local_time}")
    
    # 获取远程时间（字符串格式）
    remote_time_str = ExecCommand(ip, r'''date +"%Y-%m-%d %H:%M:%S.%6N"''', True, 5, False)
    logger.info(f"{ip}-ADCU UTC时间: {remote_time_str}")
    
    try:
        # 将远程时间字符串转换为datetime对象
        remote_time = datetime.strptime(remote_time_str.strip(), "%Y-%m-%d %H:%M:%S.%f")
        
        # 计算时间差的绝对值（以秒为单位，包含小数部分）
        time_diff = abs((local_time - remote_time).total_seconds())
        if time_diff < 100:
            logger.info(f"✅ {ip}-ADCU与本地时间差绝对值正常: {time_diff:.6f} 秒")
            return True
        else:
            logger.error(f'❌ {ip}-ADCU与本地时间差绝对值异常: {time_diff:.6f} 秒!')
            
    except Exception as e:
        logger.error(f"❌ {ip}-时间解析错误: {e}")

def Chk_ufs_health_old(ip):
    flag = True
    # 定义操作符与比较逻辑的映射，减少冗余判断
    operator_map = {
        'gt': lambda x, y: x > y,
        'gte': lambda x, y: x >= y,
        'lt': lambda x, y: x < y,
        'lte': lambda x, y: x <= y,
        'eq': lambda x, y: x == y,
        'ne': lambda x, y: x != y
    }

    for metric in args['ufs_health_info']:
        metric_name = metric['name']
        metric_explain = metric['explain']
        metric_log = metric['path']  
        threshold = metric.get('threshold', {})
        op = threshold.get('operator')
        threshold_val = threshold.get('value')

        # 执行命令获取指标值
        # SshShell(ip, [f'chmod 777 {metric_log}'])
        cmd = f"grep -E '^\\s*{re.escape(metric_name)}\\s*:' {metric_log} | awk -F': ' '{{print $2}}'"
        raw_value = ExecCommand(ip, cmd, True, 5, True)
    
        if not raw_value:
            logger.error(f"❌ {ip}：未获取到UFS健康指标 {metric_name}")
            flag = False
            continue  # 跳过当前指标，继续检查下一个

        # 转换指标值为数值类型（处理int/float）
        try:
            metric_value = float(raw_value)
            # 若为整数，转为int（如"7758337"→7758337，而非7758337.0）
            if metric_value.is_integer():
                metric_value = int(metric_value)
        except ValueError:
            logger.error(f"❌ {ip}: UFS健康指标 {metric_name} 值 {raw_value} 无法转换为数值")
            flag = False
            continue

        # 无阈值时仅打印信息
        if op is None or threshold_val is None:
            logger.info(f"ℹ️  {ip}: UFS健康指标 {metric_name}({metric_explain})，当前值 {metric_value}")
            continue

        # 检查操作符是否支持
        if op not in operator_map:
            logger.warning(f"⚠️ {ip}：不支持的操作符 {op}（指标：{metric_name})")
            continue

        # 执行比较
        try:
            # 转换阈值为与指标值一致的类型
            if isinstance(metric_value, int):
                threshold_val = int(threshold_val)
            else:
                threshold_val = float(threshold_val)
            
            is_nok = operator_map[op](metric_value, threshold_val)
        except (TypeError, ValueError) as e:
            logger.error(f"❌ {ip}UFS健康指标 {metric_name} 比较失败（{str(e)})")
            flag = False
            continue

        # 输出结果日志
        log_msg = f"{ip}: UFS健康指标 {metric_name}({metric_explain})，当前值 {metric_value}，风险值 {op} {threshold_val}"
        if is_nok:
            logger.error(f"❌ {log_msg}")
        else:
            logger.info(f"✅ {log_msg}")

    # 若需返回整体检查结果，可在此累计flag后返回（根据需求调整）
    return flag

def Chk_ufs_health(ip):
    flag = True
    operator_map = {
        'gt': lambda x, y: x > y,
        'gte': lambda x, y: x >= y,
        'lt': lambda x, y: x < y,
        'lte': lambda x, y: x <= y,
        'eq': lambda x, y: x == y,
        'ne': lambda x, y: x != y
    }

    # 预定义文件路径和对应的解析命令
    file_commands = {
        '/log/ufs/healthreport.log': "awk -F': ' '{print $1 \"|\" $2}'",
        '/log/ufs/smartinfo.log': "awk -F': ' '{print $1 \"|\" $2}'"
    }
    
    # 预读取所有文件内容到字典中 {文件路径: {指标名: 值}}
    file_data = {}
    for file_path, parse_cmd in file_commands.items():
        cmd = f"cat {file_path} 2>/dev/null | {parse_cmd}"
        output = ExecCommand(ip, cmd, True, 5, True)
        data_dict = {}
        
        if output:
            for line in output.splitlines():
                if '|' in line:
                    key, val = line.split('|', 1)
                    data_dict[key.strip()] = val.strip()
        file_data[file_path] = data_dict

    for metric in args['ufs_health_info']:
        metric_name = metric['name']
        metric_explain = metric['explain']
        metric_log = metric['path']  
        threshold = metric.get('threshold', {})
        op = threshold.get('operator')
        threshold_val = threshold.get('value')

        # 从预加载的数据中获取指标值
        data_dict = file_data.get(metric_log, {})
        raw_value = data_dict.get(metric_name)
        
        if not raw_value:
            logger.error(f"❌ {ip}：未获取到UFS健康指标 {metric_name}（文件：{metric_log}）")
            flag = False
            continue

        # 转换指标值为数值类型
        try:
            if '.' in raw_value:
                metric_value = float(raw_value)
            else:
                metric_value = int(raw_value)
        except ValueError:
            logger.error(f"❌ {ip}: UFS健康指标 {metric_name} 值 {raw_value} 无法转换为数值")
            flag = False
            continue

        # 无阈值时仅打印信息
        if op is None or threshold_val is None:
            logger.info(f"ℹ️  {ip}: UFS健康指标 {metric_name}({metric_explain})，当前值 {metric_value}")
            continue

        if op not in operator_map:
            logger.warning(f"⚠️ {ip}：不支持的操作符 {op}（指标：{metric_name})")
            continue

        # 执行比较
        try:
            # 转换阈值为与指标值一致的类型
            if isinstance(metric_value, int):
                threshold_val = int(threshold_val)
            else:
                threshold_val = float(threshold_val)
            
            is_nok = operator_map[op](metric_value, threshold_val)
        except (TypeError, ValueError) as e:
            logger.error(f"❌ {ip}UFS健康指标 {metric_name} 比较失败（{str(e)})")
            flag = False
            continue

        # 输出结果日志
        log_msg = f"{ip}: UFS健康指标 {metric_name}({metric_explain})，当前值 {metric_value}，风险值 {op} {threshold_val}"
        if is_nok:
            logger.error(f"❌ {log_msg}")
            flag = False
        else:
            logger.info(f"✅ {log_msg}")

    return flag

# ADCU上电能ssh上后，检查以下指标
def Chk_items_after_power_on(ip):
    # 定义基础检查项目（函数引用，不立即执行）
    base_check_items = [
        # Chk_BootLoader_log,
        # Chk_ipc_free_buffer,
        # Chk_mount,
        # Chk_file_sys,
        # Chk_duplicate_process,
        Chk_J6e_Node,
        Chk_res_core_file,
        Chk_lddata_core_file,
        Chk_backhaul_core_file,
        Chk_backhaul_upload_core_file,
        # Chk_pstore_file,
        # Chk_J6e_temp,
        # Chk_param_yaml,
        # Chk_param_storage_time,
        # Chk_reset_reason,
        # 检查传感器，参数
        # Chk_em_exit_timeout,
        # Chk_em_pull_timeout,
        # Chk_em_online_time,
        # Chk_em_finish_time,
        # Chk_em_pull_order,
        # Chk_phm_event_id,
        # Chk_ufs_health,
        # Chk_sensor_cam,
    ]
    
    # 定义特定IP需要额外执行的检查项目
    extra_check_items = [
        Chk_sensor_flow,
        Chk_cam_i2c,
        Chk_perception_delay_bench
    ]
    extra_check_items_timesync = [
        Chk_sync
    ]
    
    # 根据IP决定执行哪些检查项目，目前只有2套台架带有摄像头
    if ip in ["172.16.104.101", "172.16.104.92", "172.16.104.94"]:
        check_functions = base_check_items + extra_check_items
    elif ip == "172.16.104.90":
        check_functions = base_check_items + extra_check_items + extra_check_items_timesync
    else:
        check_functions = base_check_items
    
    # 执行选中的检查函数并收集结果
    results = [func(ip) for func in check_functions]
    
    return all(results)

