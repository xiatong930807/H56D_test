# @Created at: 2025/03/04 19:02:15
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: describe your code here


import paramiko

class SSHClientManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SSHClientManager, cls).__new__(cls)
        return cls._instance

    def __init__(self, ip='172.16.9.23', port=22, username='caros', password='Csec@keyL7256'):
        self.server_ip = ip
        self.port = port
        self.username = username
        self.password = password
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.connected = False

    def connect(self):
        if not self.connected:
            self.client.connect(self.server_ip, port=self.port, username=self.username, password=self.password)
            self.connected = True

    def close(self):
        if self.connected:
            self.client.close()
            self.connected = False

    def exec_command(self, command):
        self.connect()
        stdin, stdout, stderr = self.client.exec_command(command)
        return stdout.read(), stderr.read()

    def put_file(self, local_path, remote_path):
        self.connect()
        sftp = self.client.open_sftp()
        sftp.put(local_path, remote_path)
        sftp.close()

    def get_file(self, local_path, remote_path):
        self.connect()
        sftp = self.client.open_sftp()
        sftp.get(remote_path, local_path)
        sftp.close()


# 使用示例
if __name__ == "__main__":
    server_ip = "your_server_ip"
    username = "your_username"
    password = "your_password"  # 使用密钥连接可忽略此行

    ssh_manager1 = SSHClientManager(server_ip, username, password)
    ssh_manager2 = SSHClientManager(server_ip, username, password)

    print(ssh_manager1 is ssh_manager2)  # 这将输出 True，表示同一个实例

    # 执行命令
    output, error = ssh_manager1.exec_command('pgrep -f ess_function_shadow')
    if output:
        print("Process ess_function_shadow is running on the server.")
    else:
        print("Process ess_function_shadow is not running on the server.")

    # 传输文件
    ssh_manager1.transfer_file('local_file.txt', '/remote_path/remote_file.txt')

    # 关闭连接
    ssh_manager1.close()
