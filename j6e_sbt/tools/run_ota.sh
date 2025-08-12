#!/bin/bash
# @Created at: 2025/03/11 14:06:33
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: shell script for fota

# 检查是否提供了日志文件路径作为参数
if [ $# -ne 1 ]; then
    echo "用法: $0 <日志文件路径>"
    exit 1
fi

log_path="$1"
# 清空日志文件
> "$log_path"
# 创建日志文件并设置权限
touch "$log_path"
chmod 666 "$log_path"

# 配置参数
timeout_1=1800
timeout_4=30
timeout_8=5
timeout_9=5
check_timeout=30

# 使用coproc启动目标程序，捕获其标准输入和输出
coproc UPDATE_CLIENT {
    bash /app/bin/updateclient/launch_update_client.sh 2>&1 | while read -r line; do
        line=$(echo "$line" | tr -cd '[:print:]\n')
        echo "$line"
        echo "$line" >> "$log_path"
    done
}

target_pid=$UPDATE_CLIENT_PID
# 获取coproc的输入文件描述符
client_input=${UPDATE_CLIENT[1]}

echo "程序已启动，目标程序 PID: $target_pid" >> "$log_path"

# 发送命令函数
send_cmd() {
    command="$1"
    # 检查目标程序是否存活
    if ! ps -p "$target_pid" > /dev/null 2>&1; then
        echo "错误：目标程序已退出，无法发送命令" >> "$log_path"
        exit 1
    fi
    echo "Sent command: $command" >> "$log_path"
    echo "$command" >&$client_input
    sleep 1  # 适当等待命令处理
}

# 等待输出的函数（同原脚本，略作调整）
wait_for_output() {
    local pattern="$1"
    local timeout="$2"
    local start_time=$(date +%s)
    
    # 将输入模式转换为精确匹配的正则表达式
    # 转义特殊字符并添加行首行尾锚定
    local escaped_pattern=$(sed -e 's/[][\.^*$]/\\&/g' <<< "$pattern")
    local regex_pattern="^${escaped_pattern}$"

    while :; do
        # 使用精确正则匹配
        if grep -qE "$regex_pattern" "$log_path"; then
            echo "匹配到内容: $pattern"
            return 0
        fi

        # 检查超时
        if (( $(date +%s) - start_time >= timeout )); then
            echo "等待超时，未匹配到内容: $pattern"
            return 1
        fi
        sleep 1
    done
}

# 主流程
{
    sleep 5  # 初始等待

    send_cmd 9
    if wait_for_output "enter update mode" $timeout_9; then
        # ...后续流程与原脚本相同，发送其他命令并检测输出...
        # 示例后续流程：
        start_check_time=$(date +%s)
        found=false
        while :; do
            current_check_time=$(date +%s)
            if (( current_check_time - start_check_time >= check_timeout )); then
                echo "进入升级模式失败，未收到 GetUpdateMode...Update mode" >> "$log_path"
                break
            fi
            send_cmd 8
            if wait_for_output "GetUpdateMode...Update mode" $timeout_8; then
                found=true
                break
            fi
            sleep 5
        done

        if $found; then
            send_cmd 1
            if wait_for_output "#######update all success~~~~#######" $timeout_1; then
                echo "升级成功" >> "$log_path"
                send_cmd 4
                if wait_for_output "Activate Success" $timeout_4; then
                    echo "切面成功" >> "$log_path"
                else
                    echo "切面失败" >> "$log_path"
                fi
            else
                echo "等待升级完成超时" >> "$log_path"
            fi
        fi
    else
        echo "发送进入升级模式失败" >> "$log_path"
    fi

    # 清理
    kill $target_pid 2>/dev/null
    wait $target_pid 2>/dev/null
} 