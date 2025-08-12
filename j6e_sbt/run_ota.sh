#!/bin/bash

# 配置参数
log_path="/ld_data/wuyipeng/ota.log"
timeout_1=1800        # 1800秒=30分钟
timeout_4=30          # 30秒
timeout_8=5           # 5秒
timeout_9=5           # 5秒

# 检查并设置日志文件权限
touch "$log_path"
chmod 666 "$log_path"

# 创建命名管道处理输入
input_pipe="/tmp/update_input"
mkfifo "$input_pipe"
chmod 666 "$input_pipe"
echo "命名管道已创建: $input_pipe"

# 启动交互程序并重定向
# 使用 stdbuf 禁用缓冲，并使用 grep 过滤
stdbuf -oL -eL bash /app/bin/updateclient/launch_update_client.sh < "$input_pipe" 2>&1 | \
    grep -v -e '^exit' -e '^Please select cmd' > "$log_path" &
pid=$!
echo "程序已启动，PID: $pid"

# 发送命令函数
send_cmd() {
    local cmd="$1"
    echo "准备发送命令: $cmd"
    if [ -w "$input_pipe" ]; then
        echo -e "$cmd\n" >> "$input_pipe"  # 确保命令后面带有换行符
        sync "$log_path"  # 刷新日志文件缓存
        sleep 0.5  # 给程序处理时间
        echo "命令 $cmd 已发送"
    else
        echo "管道 $input_pipe 不可写，无法发送命令 $cmd"
    fi
}

# 等待输出的函数
wait_for_output() {
    local pattern="$1"
    local timeout="$2"
    local start_time=$(date +%s)

    while :; do
        sync "$log_path"  # 刷新日志文件缓存
        # 检查日志中是否出现目标内容
        if grep -q "$pattern" "$log_path"; then
            echo "匹配到内容: $pattern"
            return 0
        fi

        # 检查是否超时
        local current_time=$(date +%s)
        if (( current_time - start_time >= timeout )); then
            echo "等待超时，未匹配到内容: $pattern"
            return 1
        fi

        sleep 1
    done
}

# 主流程
{
    sleep 10  # 初始等待时间增加到10秒

    # 第一阶段发送8
    send_cmd 8
    if wait_for_output "GetUpdateMode...Update mode" $timeout_8; then
        # 找到升级模式
        send_cmd 1
        if wait_for_output "update all success" $timeout_1; then
            echo "升级成功"
            send_cmd 4
            if wait_for_output "Activate Success" $timeout_4; then
                echo "切面成功"
            else
                echo "切面失败"
            fi
        else
            echo "等待升级完成超时"
        fi
    else
        # 未找到升级模式，发送9
        send_cmd 9
        if wait_for_output "enter update mode" $timeout_9; then
            sleep 60  # 等待60秒
            send_cmd 8
            if wait_for_output "GetUpdateMode...Update mode" $timeout_8; then
                send_cmd 1
                if wait_for_output "update all success" $timeout_1; then
                    echo "升级成功"
                    send_cmd 4
                    if wait_for_output "Activate Success" $timeout_4; then
                        echo "切面成功"
                    else
                        echo "切面失败"
                    fi
                else
                    echo "二次等待升级超时"
                fi
            else
                echo "二次进入升级模式失败"
            fi
        else
            echo "进入恢复模式失败"
        fi
    fi

    # 清理
    kill $pid 2>/dev/null
    rm "$input_pipe"
} &

# 等待后台任务完成
wait