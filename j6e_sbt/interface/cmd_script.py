'''
Author: yipeng.wu
Date: 2024-10-12 14:14:28
LastEditors: Do not edit
LastEditTime: 2024-10-12 14:33:24
Description: 
'''
# @Created at: 2024/10/12 14:16:02
# @Author: yipeng.wu@jiduauto.com
# @Desc: cmd interface
import platform
import subprocess
import time
from conftest import args
from scripts.init_logger import Logger
logger = Logger(__name__).get_log()

def run_cmd_command(command, shell_flag=True):
	process = subprocess.Popen(command, shell=shell_flag)

	stdout, stderr = process.communicate(timeout=3600*3)

	if process.returncode == 0:
		logger.info("Command executed successfully.")
	else:
		logger.warning("Command execution failed. Error message:")
		logger.warning(process.returncode)
		logger.warning(stderr)


def JiduFlash_cmd(bin, keyinfo):
	time.sleep(5)
	# 刷写工具
	flash_project_path = args['flash_py']
	yml_path = args['sig_yml']
	sys = platform.system()
	if sys == "Windows":
		flash_cmd = f"cd {flash_project_path} && D: && python calibra.py --ip 172.16.9.21 --port 13400 --bin_path {bin} --signal {yml_path} --key_info {keyinfo}"
	else:
		flash_cmd = f"cd {flash_project_path} && python3 calibra.py --ip 172.16.9.21 --port 13400 --bin_path {bin} --signal {yml_path} --key_info {keyinfo}"

	logger.info(f'excute cmd: "{flash_cmd}"')
	run_cmd_command(flash_cmd)
	logger.info('---flash ACU by python project')

