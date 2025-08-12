# @Created at: 2025/03/04 19:01:46
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here

import base64
import datetime
import json
import os
import re
import subprocess
import logging
import paramiko
import pytest
import pytest_html
import requests
import yaml
from multiprocessing import Manager
from interface.relay_control import RelayController

manager = Manager()
relay_lock = manager.Lock()  # 跨进程锁

# 读yaml配置文件 - pytest默认会首先执行conftest.py下的部分内容，因此这里可以直接获取args信息
with open('./aeb_swtest_cfg.yml', 'r', encoding='utf8') as f:
    args = yaml.safe_load(f)

def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "relay_channel(channel): 标记测试用例使用的继电器通道"
    )

# @pytest.fixture(scope="function")
# def relay_controller(request):
#     # 根据测试标记动态分配继电器通道
#     relay_com = args['relay_com']
#     marker = request.node.get_closest_marker("relay_channel")
#     if not marker:
#         # pytest.skip("未指定继电器通道")
#         pytest.fail("测试用例必须标记 @pytest.mark.relay_channel(channel)")
#     channel = marker.args[0]
    
#     with relay_lock:  # 确保串口操作互斥
#         relay = RelayController(relay_com)
#         yield relay, channel
#         relay.close_serial()


@pytest.hookimpl(tryfirst=True)
def pytest_addoption(parser):
    """ 设置pytest传参参数 """
    parser.addoption("--test_module", action="store", default=f"{args['test_module']}", help="测试模块")
    parser.addoption("--test_version", action="store", default=f"{args['test_version']}", help="acu版本")
    parser.addoption("--report_name", action="store", default=f"{args['report_name']}", help="飞书报告") # 飞书报告用

    parser.addoption("--check_index", action="store", default=0, help="")


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """ session启动之前的全局配置; 如果启动pytest传参, 用传参的值; 否则用默认参数; """
    test_module = config.getoption("--test_module")
    args['test_module'] = test_module
    test_version = config.getoption("--test_version")
    args['test_version'] = test_version
    report_name = config.getoption("--report_name")
    args['report_name'] = report_name
    check_index = config.getoption("--check_index")
    args['check_index'] = check_index

    # test_version_data = os.path.join(os.getcwd(), f'./data/{test_module}', args['test_version'])
    test_version_data = os.path.join(os.getcwd(), 'data', test_module, args['test_version'])
    # os.makedirs(test_version_data, exist_ok=True)
    try:
        os.makedirs(test_version_data, exist_ok=True)
        print(f"目录已创建/确认存在：{test_version_data}")
    except Exception as e:
        print(f"目录创建失败：{e}")
        test_version_data = os.path.join(os.getcwd(), 'temp_logs')
        os.makedirs(test_version_data, exist_ok=True)

    args['test_version_data'] = test_version_data

    report_dir = os.path.join(os.getcwd(), f"./report/{args['test_module']}/{test_version}")
    os.makedirs(report_dir, exist_ok=True)
    report_name = f"{report_dir}/{datetime.datetime.now().strftime('%Y_%m_%d-%H_%M_%S')}.html"
    config.option.htmlpath = report_name
    print(f"Report will be saved as: {report_name}")
    
    if args['Gigabit']:
         args['network'] = 'slave_1000'
    else:
        args['network'] = 'slave_100'
    config.case_args = args


@pytest.fixture
def case_args(request):
    """ args夹具, 给每个用例的参数case_args """
    return request.config.case_args

@pytest.fixture(scope="session", autouse=True)
def set_log_levels():
    # 设置 paramiko 相关模块的日志级别为 WARNING
    logging.getLogger("paramiko.transport").setLevel(logging.WARNING)
    logging.getLogger("paramiko.client").setLevel(logging.WARNING)
    logging.getLogger("paramiko.channel").setLevel(logging.WARNING)

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """ 每个用例执行前中后处理逻辑, 生成图表, 上传飞书数据库等 """
    outcome = yield # 用例执行
    report = outcome.get_result() # 获取用例结果

    if call.when == "call":
        test_name = item.name
        match = re.search(r'\[(.*?)(?:-.*)?\]', test_name) # 根据测试用例名, []内部的, 添加对应图片到报告中
        if match:
            case_name = match.group(1)
            image_file = os.path.join(args['test_version_data'], f'{case_name}.png') # case_name画图
            if os.path.exists(image_file):
                with open(image_file, "rb") as image_rb:
                    base64_image = base64.b64encode(image_rb.read()).decode('utf-8')
                    image_tag = f'<img src="data:image/png;base64,{base64_image}" alt="" style="max-width:100%; width:auto;" />'
                    extras = getattr(report, 'extras', [])
                    extras.append(pytest_html.extras.html(image_tag))
                    report.extras = extras

            caseInfo = {} # 上传用例结果到报告平台数据库
            caseInfo['report_name'] = args['report_name']
            caseInfo['suite_name'] = test_name.split('[')[0]
            caseInfo['case_name'] = case_name
            caseInfo['start_time'] = datetime.datetime.fromtimestamp(call.start).strftime('%Y-%m-%d %H:%M:%S')
            caseInfo['end_time'] = datetime.datetime.fromtimestamp(call.stop).strftime('%Y-%m-%d %H:%M:%S')
            caseInfo['case_doc'] = item.name
            caseInfo['status'] = 'PASS' if report.passed == True else 'FAIL'
            caseInfo['message'] = ''
            caseInfo['exec_vars'] = json.dumps({'log_path': f"{args['test_module']}/{args['test_module']}_{args['report_name']}"}, ensure_ascii=False)
            val = '`'.join(list(caseInfo.values()))
            data = val.encode('utf-8')
            # resp = requests.post(args['UPLOAD_API'], data, headers={'Content-Type': 'text/plain; charset=UTF-8'})
            # print(resp.json())


def pytest_html_report_title(report):
    """ 修改报告environment标题 """
    report.title = f"{args['test_module']}_Report"


@pytest.hookimpl(optionalhook=True)
def pytest_metadata(metadata: dict):
    """ 修改报告environment表格 """
    metadata['版本信息'] = args['test_version']
    metadata['测试时间'] = datetime.datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    metadata['所属部门'] = '智驾软件平台'
    metadata['测试人员'] = '吴益鹏'


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    """ 测试结束后处理逻辑, 报告合并, 上传报告到67服务器等 """
    
    local_report = config.option.htmlpath
    local_report_dir = os.path.dirname(local_report)
    merged_report = f"./{args['test_module']}.html"
    command = f"pytest_html_merger -i {local_report_dir} -o {merged_report} -t {args['test_module'].upper()}_PIL_REPORT"
    # print(f'merging report: {command}')
    # try:
    #     result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
    # except subprocess.CalledProcessError as e:
    #     print(f"merge report error: {e.stderr}")

    # print(f"start uploading merged report html file..")
    # ssh_client = paramiko.SSHClient()
    # ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy()) # 允许连接不在 known_hosts 文件中的主机
    # try:
    #     ssh_client.connect('172.16.9.67', username='chenyuxue', password='123456', port=22) # 连接服务器
    #     sftp_client = ssh_client.open_sftp() # 打开 sftp 通道
    #     remote_directory = f"/home/chenyuxue/report/{args['test_module']}"
    #     remote_file = f"{remote_directory}/{args['test_version']}.html"
    #     stdin, stdout, stderr = ssh_client.exec_command(f'test -d {remote_directory} && echo "exists" || echo "not exists"')
    #     result = stdout.read().decode().strip()
    #     if result == "not exists":
    #         ssh_client.exec_command(f'mkdir -p {remote_directory}')
    #         print(f"Created directory: {remote_directory}")
    #     sftp_client.put(merged_report, remote_file)
    #     print(f"Successfully upload {merged_report} to 172.16.9.67:{remote_file}\nclick report url --> http://172.16.9.67:23810/{args['test_module']}/{args['test_version']}")
    # except Exception as e:
    #     print(f"upload {merged_report} failed!, error:{e}")
    # finally:
    #     ssh_client.close()

    # import zipfile
    # zipf = zipfile.ZipFile(f"{args['test_version_data']}/images.zip", 'w', zipfile.ZIP_DEFLATED)
    # for root, dirs, files in os.walk(args['test_version_data']):
    #     for file in files:
    #         if file.endswith('.png'):
    #             file_path = os.path.join(root, file)
    #             arcname = os.path.join("images", os.path.basename(file_path))
    #             zipf.write(file_path, arcname=arcname)
    # zipf.close()
    # zip_size = os.path.getsize(f"{args['test_version_data']}/images.zip")
    # if zip_size != 0:
    #     url = 'https://test-platform.jiduprod.com/api/test-doc/v1/upload_report_image'
    #     files=[('file', ('images.zip', open(f"{args['test_version_data']}/images.zip",'rb'), 'application/zip'))]
    #     data = {'run_unique_key': args['report_name']}
    #     ret = requests.post(url, data=data, files=files)
    #     print(ret.text)
