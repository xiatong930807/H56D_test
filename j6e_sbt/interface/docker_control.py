# -*- coding: utf-8 -*-

# @Created at: 2025/03/04 19:02:33
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here

import re
import io
import tarfile
import os
import docker
import docker.constants
import docker.types
import json
# from scripts.auto_gear_shift.init_logger import *


def exec_print(container:docker.constants, cmd:str):
    _,stream = container.exec_run(cmd, stream=True)
    for line in stream:
        line_decode = line.decode('utf-8').strip()
        if line_decode != '':
            print(line_decode)
            # logger.info(line_decode)


def get_container(client:docker.DockerClient, config):
    container_dict = {}
    for container in client.containers.list(all=True):
        container_dict[container.name] = container.status
    
    if 'jidl_build' in container_dict.keys():
        container = client.containers.get('jidl_build')
        if container_dict['jidl_build'] != 'running':
            container.start()
    else:
        container = client.containers.create(**config)
        container.start()
    return container


def update_acu_build(container:docker.constants, diff:int=5):
    now_version = None
    last_version = None
    _,stream = container.exec_run('sudo acu_build --version', stream=True)
    for line in stream:
        line_decode = re.sub(r'\x1b\[([0-9,A-Z]{1,2}(;[0-9]{1,2})?)?[m|K]?', '', line.decode('utf-8').strip())

        match_n = re.search(re.escape('acu-build version:') + r"(\d+)", line_decode)
        if match_n is not None:
            now_version = int(match_n.group(1))
        
        match_l = re.search(re.escape('落后于最新版本 ') + r"(\d+)", line_decode)
        if match_l is not None:
            last_version = int(match_l.group(1))
    
    if None not in [now_version, last_version]:
        if last_version - now_version > diff:
            exec_print(container, 'sudo acu_build --update')
        else:
            print(f"version diff < {diff}")
            # logger.info(f"version diff < {diff}")
            
    exec_print(container, 'sudo acu_build --version')


def change_basic_sw(container:docker.constants, basic_sw_version:str):
    basic_sw_version_now = None
    _,stream = container.exec_run('acu_build -l', stream=True)
    for line in stream:
        line_decode = re.sub(r'\x1b\[([0-9,A-Z]{1,2}(;[0-9]{1,2})?)?[m|K]?', '', line.decode('utf-8').strip())
        
        match = re.search(re.escape('Base software version is ') + r"(\d{10}[a-zA-Z]{3})", line_decode)
        if match is not None:
            print(line_decode)
            # logger.info(line_decode)
            basic_sw_version_now = match.group(1)
        
        if 'Base software version is ' in line_decode:
            break
    
    if (basic_sw_version_now is None) or (basic_sw_version_now.lower() != basic_sw_version.lower()):
        exec_print(container, f'acu_build -b {basic_sw_version}')


def put_folder_to_container(container:docker.constants, folder_list: list):
    for folder in folder_list:
        folder_in_container = folder.split('/')[-1]
        tarstream = io.BytesIO()
        exec_print(container, f'sudo rm -rf /home/jidudev/{folder_in_container}')
        exec_print(container, f'mkdir /home/jidudev/{folder_in_container}')
        with tarfile.TarFile(fileobj=tarstream, mode='w') as tar:
            for root, dirs, files in os.walk(folder):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, folder)
                    tar.add(file_path, arcname=arcname)

        container.put_archive(f'/home/jidudev/{folder_in_container}', tarstream.getvalue())
        tar.close()


def copy_file_from_container(container:docker.constants, container_path, local_path):
    file_like = io.BytesIO()
    bits, stat = container.get_archive(container_path)
    for chunk in bits:
        file_like.write(chunk)
    file_like.seek(0)
    
    with tarfile.open(fileobj=file_like) as tar:
        member = tar.getmembers()[0]  # 假设只有一个文件
        with open(local_path, 'wb') as f:
            f.write(tar.extractfile(member).read())

def build_mock_cyber(container:docker.constants, basic_sw):
    exec_print(container, f"/bin/bash -c 'cd /home/jidudev/mock_tool_ags_cyber && acu_build -p mock_ags_cyber --parallel 8'")
    _,stream = container.exec_run('ls /home/jidudev/mock_tool_ags_cyber', stream=True)
    for line in stream:
        line_decode = re.sub(r'\x1b\[([0-9,A-Z]{1,2}(;[0-9]{1,2})?)?[m|K]?', '', line.decode('utf-8').strip())
        for line in line_decode.split('\n'):
            if 'orin.tar.gz' in line:
                container_path = f'/home/jidudev/mock_tool_ags_cyber/{line}'
                local_path = f'../data/package/mock_cyber_{basic_sw}.tar.gz'
    
    copy_file_from_container(container, container_path, local_path)


def build_Tools_Utils(container:docker.constants, local_path='./'):
    exec_print(container, "pip install gitpy -i https://pypi.tuna.tsinghua.edu.cn/simple/")
    exec_print(container, "/bin/bash -c 'cd /home/jidudev/Tools_Utils_complie && python update_Tools_Utils.py'")
    _,stream = container.exec_run('ls /home/jidudev/Tools_Utils_complie', stream=True)
    for line in stream:
        line_decode = re.sub(r'\x1b\[([0-9,A-Z]{1,2}(;[0-9]{1,2})?)?[m|K]?', '', line.decode('utf-8').strip())
        for line in line_decode.split('\n'):
            if 'Tools_Utils_' in line:
                container_path = f'/home/jidudev/Tools_Utils_complie/{line}'
                local_path = os.path.join(local_path, line)
    copy_file_from_container(container, container_path, local_path)


def update_Tools_Utils_info(carina, jidl):
    config_json_path = './common/soa_autotest/Tools_Utils_complie/config.json'
    with open(config_json_path, 'r') as config_json_file:
        config_json_dict = json.load(config_json_file)
    config_json_file.close()

    config_json_dict['Carina'] = carina
    config_json_dict['JIDL'] = jidl
    config_json_dict['Module_verison'] = f'{carina}_{jidl}'

    with open(config_json_path, 'w') as new_config_json_file:
        json.dump(config_json_dict, new_config_json_file, indent=4)

# def compile_all(basic_sw_version, carina_version, jidl_version, mock_cyber_flag, Tools_Utils_flag):
def compile_all(basic_sw_version, carina_version, jidl_version, local_path):
    update_Tools_Utils_info(carina_version, jidl_version)

    client = docker.from_env()
    container_config = {
        "image": 'docker.jidudev.com/acu_dockerimages/acu-build-cuda:1.008.266',
        "name": 'jidl_build',
        "detach": True,
        "tty": True
    }

    container = get_container(client, container_config)
    update_acu_build(container)
    change_basic_sw(container, basic_sw_version)
    put_folder_to_container(container, ['./common/soa_autotest/Tools_Utils_complie'])
    # if not mock_cyber_flag:
    #     build_mock_cyber(container, basic_sw_version)
    build_Tools_Utils(container, local_path)

    # jidl文件拷到本地
    import subprocess
    from conftest import args
    cmd = f"docker cp {container_config['name']}:/home/jidudev/Tools_Utils_complie/idl/AutonomousDriving {args['test_version_data']}"
    subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    container.stop()

