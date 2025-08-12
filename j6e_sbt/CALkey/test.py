import subprocess
def generate_key(seed_hex, security_level, variant):
    # 调用 EXE，传递参数
    result = subprocess.run(
        ["D:\j6e_sbt\CALkey\calculatekey\calcuatekey.exe", seed_hex, str(security_level), variant],
        capture_output=True,
        text=True
    )



    # 检查返回值
    if result.returncode == 0:
        # 提取输出的 Key（示例：生成的Key: 0123456789ABCDEF）
        key = result.stdout.strip().split(": ")[1]
        return key
    else:
        raise RuntimeError(f"生成失败: {result.stderr}")


# 示例调用
if __name__ == "__main__":
    seed = "4B36F95D"
    security_level = 1
    variant = "default"
    seed_hex_list = ["2F F7 75 CE", "93997FBE", "68417F12", "4B36F95D"]
    key_hex_list = ["738E8815", "5748CA05", "AC90CAA9", "8FE74CE6"]
    for i in range(4):
        try:
            seed=seed_hex_list[i]
            key = generate_key(seed, security_level, variant)
            if key==key_hex_list[i]:
                print(f"😁生成的 Key: {key}")
            else:
                print("ERROR")
        except Exception as e:
            print(f"错误: {e}")