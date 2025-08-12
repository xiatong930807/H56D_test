import subprocess
import time
import os
from tqdm import tqdm
from typing import Dict, List, Optional, Union
from scripts.init_logger import Logger

logger = Logger(__name__).get_log()

class ADBDevice:
    @staticmethod
    def _execute_command(device_id: Optional[str], cmd: list) -> Dict:
        """
        执行ADB命令的基础方法（静态方法，支持动态设备ID）

        :param device_id: 设备序列号（多设备时必填）
        :param cmd: 具体命令参数列表
        :return: 包含执行结果的字典（success, output, error, returncode）
        """
        full_cmd = ["adb"]
        if device_id:
            full_cmd.extend(["-s", device_id])
        full_cmd += cmd

        try:
            result = subprocess.run(
                full_cmd,
                capture_output=True,
                text=True,
                timeout=300  # 设置超时时间，避免长时间阻塞
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip(),
                "error": result.stderr.strip(),
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            logger.error(f"ADB命令 {full_cmd} 执行超时")
            return {
                "success": False,
                "output": "",
                "error": "ADB命令执行超时",
                "returncode": -1
            }
        except Exception as e:
            logger.error(f"执行ADB命令 {full_cmd} 时发生异常: {e}")
            return {
                "success": False,
                "output": "",
                "error": str(e),
                "returncode": -1
            }

    @classmethod
    def shell_cmd(cls, device_id: Optional[str], shell_command: str) -> Dict:
        """
        在指定设备上执行Shell命令（类方法，支持动态传入设备ID）

        :param device_id: 设备序列号（多设备时必填，单设备可None）
        :param shell_command: 要执行的Shell命令字符串
        :return: 执行结果字典
        """
        return cls._execute_command(device_id, ["shell", shell_command])

    @classmethod
    def adb_push(cls, device_id: Optional[str], local_path: str, device_path: str) -> Dict:
        """
        向指定设备推送文件/目录（类方法，支持动态传入设备ID）

        :param device_id: 设备序列号（多设备时必填，单设备可None）
        :param local_path: 本地文件/目录路径
        :param device_path: 设备目标路径
        :return: 推送结果字典
        """
        # 检查本地文件是否存在
        if not os.path.exists(local_path):
            logger.error(f"本地文件/目录 {local_path} 不存在")
            return {
                "success": False,
                "output": "",
                "error": f"本地文件/目录 {local_path} 不存在",
                "returncode": -1
            }

        # 检查设备路径是否可写
        if device_id:
            check_write_cmd = f"test -w {device_path} && echo 'writable' || echo 'not writable'"
            check_result = cls.shell_cmd(device_id, check_write_cmd)
            if check_result["success"] and "not writable" in check_result["output"]:
                logger.error(f"设备路径 {device_path} 不可写")
                return {
                    "success": False,
                    "output": "",
                    "error": f"设备路径 {device_path} 不可写",
                    "returncode": -1
                }

        return cls._execute_command(device_id, ["push", local_path, device_path])

    @classmethod
    def adb_pull(cls, device_id: Optional[str], device_path: str, local_path: str) -> Dict:
        """
        从指定设备拉取文件/目录（类方法，支持动态传入设备ID）

        :param device_id: 设备序列号（多设备时必填，单设备可None）
        :param device_path: 设备文件/目录路径
        :param local_path: 本地目标路径
        :return: 拉取结果字典
        """
        # 检查设备文件是否存在
        if device_id:
            check_exist_cmd = f"test -e {device_path} && echo 'exists' || echo 'not exists'"
            check_result = cls.shell_cmd(device_id, check_exist_cmd)
            if check_result["success"] and "not exists" in check_result["output"]:
                logger.error(f"设备文件/目录 {device_path} 不存在")
                return {
                    "success": False,
                    "output": "",
                    "error": f"设备文件/目录 {device_path} 不存在",
                    "returncode": -1
                }

        # 确保本地目录存在
        local_dir = os.path.dirname(local_path)
        if local_dir and not os.path.exists(local_dir):
            try:
                os.makedirs(local_dir, exist_ok=True)
                logger.info(f"成功创建本地目录 {local_dir}")
            except OSError as e:
                logger.error(f"创建本地目录 {local_dir} 失败: {e}")
                return {
                    "success": False,
                    "output": "",
                    "error": f"创建本地目录 {local_dir} 失败: {e}",
                    "returncode": -1
                }

        return cls._execute_command(device_id, ["pull", device_path, local_path])

def AdbShell(device_identifier: str, shell_commands: List[str]) -> List[Dict]:
    """
    按顺序执行多个ADB Shell命令

    :param device_identifier: ADB设备序列号（多设备时必填）
    :param shell_commands: 待执行的Shell命令列表（按顺序执行）
    :return: 包含每个命令执行结果的列表（每个元素为字典）
    """
    Outputs = []
    for cmd in shell_commands:
        result = ADBDevice.shell_cmd(device_id=device_identifier, shell_command=cmd)
        Outputs.append(result['output'])
        # 打印当前命令执行状态（可选，可根据需要移除）
        logger.info(f"Command: '{cmd}' \n Output: {result['output']}")
    if len(Outputs) == 1:
        return Outputs[0]
    return Outputs

def AdbPush(device_identifier: str, local_path: str, device_path: str) -> Dict:
    """
    执行ADB Push命令，将本地文件或目录推送到指定的ADB设备上，并显示上传进度。

    :param device_identifier: ADB设备序列号（多设备时必填）
    :param local_path: 本地文件/目录路径
    :param device_path: 设备目标路径
    :return: 推送结果字典，包含success, output, error, returncode等信息
    """
    if not os.path.isfile(local_path):
        logger.error(f"本地文件 {local_path} 不存在")
        return {
            "success": False,
            "output": "",
            "error": f"本地文件 {local_path} 不存在",
            "returncode": -1
        }
    file_size = os.path.getsize(local_path)
    with tqdm(total=file_size, unit='B', unit_scale=True, desc=f"上传 {os.path.basename(local_path)}") as pbar:
        def update_pbar(line):
            # 这里由于adb push没有直接的进度输出，无法精确更新
            # 简单模拟，每次更新少量进度
            pbar.update(1024)  

        try:
            result = subprocess.run(
                ["adb", "-s", device_identifier, "push", local_path, device_path],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='ignore',
                # 这里无法直接监听进度，可考虑使用其他方法
                # 此处仅为示例，无法精确显示进度
            )
            # 模拟完成剩余进度
            pbar.update(file_size - pbar.n)  
        except Exception as e:
            logger.error(f"执行ADB Push时发生异常: {e}")
            return {
                "success": False,
                "output": "",
                "error": str(e),
                "returncode": -1
            }

    return {
        "success": result.returncode == 0,
        "output": result.stdout.strip(),
        "error": result.stderr.strip(),
        "returncode": result.returncode
    }

def AdbPull(device_identifier: str, log_list: List[List[str]]) -> List[Dict]:
    """
    执行ADB Pull命令，从指定的ADB设备上拉取多个文件或目录到本地，并显示下载进度。

    :param device_identifier: ADB设备序列号（多设备时必填）
    :param log_list: 日志文件列表，格式为 [[设备文件/目录路径, 本地目标路径], ...]
    :return: 包含每个拉取操作结果的列表，每个元素为字典，包含success, output, error, returncode等信息
    """
    results = []
    for device_path, local_path in log_list:
        result = ADBDevice.adb_pull(device_id=device_identifier, device_path=device_path, local_path=local_path)
        if not result["success"]:
            logger.error(f"从设备 {device_identifier} 拉取文件 {device_path} 到 {local_path} 失败: {result['error']}")
        results.append(result)
    return results

def wait_for_adb_device(device_id: str, timeout: int = 300) -> Union[float, bool]:
    """
    等待指定ADB设备上线并返回上线时间，超时返回False

    :param device_id: ADB设备序列号（通过`adb devices`获取）
    :param timeout: 超时时间（秒），默认30秒
    :return: 设备上线时间（从函数调用到设备上线的耗时，秒）或False（超时）
    """
    start_time = time.time()
    while time.time() - start_time < timeout:
        # 执行adb devices命令
        result = subprocess.run(
            ["adb", "devices"],
            capture_output=True,
            text=True
        )
        output = result.stdout

        # 解析设备列表（跳过首行标题）
        for line in output.strip().split("\n")[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[0] == device_id and parts[1] == "device":
                # 设备状态正常，计算耗时并返回
                elapsed_time = time.time() - start_time
                return elapsed_time

        # 等待1秒后重试
        time.sleep(1)

    # 超时未找到设备
    return False
def wait_for_adb_device_offline(device_id: str, timeout: int = 300) -> Union[float, bool]:
    """
    等待指定ADB设备下线并返回下线时间，超时返回False

    :param device_id: ADB设备序列号（通过`adb devices`获取）
    :param timeout: 超时时间（秒），默认30秒
    :return: 设备下线时间（从函数调用到设备下线的耗时，秒）或False（超时未下线）
    """
    start_time = time.time()
    while time.time() - start_time < timeout:
        # 执行adb devices命令
        result = subprocess.run(
            ["adb", "devices"],
            capture_output=True,
            text=True
        )
        output = result.stdout

        # 检查设备是否在线（状态为"device"）
        device_online = False
        for line in output.strip().split("\n")[1:]:  # 跳过首行标题
            parts = line.split()
            if len(parts) >= 2 and parts[0] == device_id and parts[1] == "device":
                device_online = True
                break  # 只要发现设备在线，立即停止解析

        if not device_online:
            # 设备已下线，计算耗时并返回
            elapsed_time = time.time() - start_time
            return elapsed_time

        # 等待1秒后重试
        time.sleep(1)

    # 超时未下线
    return False

# 示例用法
if __name__ == "__main__":
    # 直接调用类方法，传入设备ID和命令（无需预先创建设备实例）
    device_id = "08348827309228a2"

    # 执行Shell命令
    shell_result = ADBDevice.shell_cmd(device_id, "cat /etc/version")
    print("Shell Command Result:")
    print(f"Success: {shell_result['success']}")
    print(f"Output: {shell_result['output']}")

    # # 推送文件
    # push_result = ADBDevice.adb_push(device_id, "local_file.txt", "/sdcard/remote_file.txt")
    # print("\nPush Result:")
    # print(f"Success: {push_result['success']}")

    # # 拉取文件
    # pull_result = ADBDevice.adb_pull(device_id, "/sdcard/remote_file.txt", "downloaded_file.txt")
    # print("\nPull Result:")
    # print(f"Success: {pull_result['success']}")