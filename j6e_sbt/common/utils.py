# encoding: utf-8
import os
import zipfile
import re
import ipaddress
import datetime

try:
    from types import UnicodeType
except ImportError:
    UnicodeType = str


def clear(path):
    if not os.path.exists(path):
        return
    for i in os.listdir(path):
        file_data = os.path.join(path, i)
        if os.path.isfile(file_data):
            os.remove(file_data)
        else:
            clear(file_data)
            os.rmdir(file_data)


def copy(src, target):
    # 如果文件存在则清空，如果文件不存在则创建文件夹
    if not os.path.exists(target):
        createDirs(target)
    else:
        clear(target)
    if os.path.isdir(src) and os.path.isdir(target):
        filelist = os.listdir(src)
        for file in filelist:
            path = os.path.join(src, file)
            if os.path.isdir(path):
                target1 = os.path.join(target, file)
                os.mkdir(target1)
                copy(path, target1)
            else:
                with open(path, 'rb') as rstream:
                    container = rstream.read()
                    path1 = os.path.join(target, file)
                    with open(path1, 'wb') as wstream:
                        wstream.write(container)


def createDirs(path):
    path = path.strip()
    path = path.rstrip(os.path.sep)
    dirs = path.split(os.path.sep)
    temp_path = dirs[0]
    for item in dirs:
        if item == temp_path:
            continue
        temp_path = temp_path + os.path.sep + item
        if os.path.isfile(temp_path):
            os.remove(temp_path)
        elif os.path.exists(temp_path):
            continue
        os.mkdir(temp_path)


def zipPath(target):
    output_name = f"{target}.zip"
    _zip = zipfile.ZipFile(output_name, "w", zipfile.ZIP_DEFLATED)
    # 多层级压缩
    for root, dirs, files in os.walk(target):
        for file in files:
            if str(file).startswith("~$"):
                continue
            filepath = os.path.join(root, file)
            write_path = os.path.relpath(filepath, target)
            _zip.write(filepath, write_path)
    _zip.close()
    return output_name


numeric = re.compile(r'[0-9]+$')
allowed = re.compile(r'(?!-)[a-z0-9-]{1,63}(?<!-)$', re.IGNORECASE)


def is_valid_hostname(hostname):
    if hostname[-1] == '.':
        # strip exactly one dot from the right, if present
        hostname = hostname[:-1]
    if len(hostname) > 253:
        return False

    labels = hostname.split('.')

    # the TLD must be not all-numeric
    if numeric.match(labels[-1]):
        return False

    return all(allowed.match(label) for label in labels)


def to_str(bstr, encoding='utf-8'):
    if isinstance(bstr, bytes):
        return bstr.decode(encoding)
    return bstr


def to_bytes(ustr, encoding='utf-8'):
    if isinstance(ustr, UnicodeType):
        return ustr.encode(encoding)
    return ustr


def to_int(string):
    try:
        return int(string)
    except (TypeError, ValueError):
        pass


def to_ip_address(ipstr):
    ip = to_str(ipstr)
    if ip.startswith('fe80::'):
        ip = ip.split('%')[0]
    return ipaddress.ip_address(ip)


def is_valid_ip_address(ipstr):
    try:
        to_ip_address(ipstr)
    except ValueError:
        return False
    return True


def parse_int(string):
    try:
        return int(string)
    except (TypeError, ValueError):
        pass


def is_valid_port(port):
    return 0 < port < 65536


# 转换以空格分割的十六进制转换成bytes
def transStr2Bytes(origin):
    result = []
    originArr = origin.split(" ")
    for item in originArr:
        result.append(int(item, 16))
    return bytes(result)


def transStr2BytesNoSpace(origin):
    if " " in origin:
        return transStr2Bytes(origin.strip())
    result = ""
    for i in range(int(len(origin) / 2)):
        result = f"{result} {origin[i * 2]}{origin[i * 2 + 1]}"
    return transStr2Bytes(result.strip())


# 将字符传换成 ASCII值
def transBytes2Str(byte_info):
    return " ".join(f"{byte:02X}" for byte in byte_info)


def printBytes(byte_info):
    print(transBytes2Str(byte_info))


regexp_str = '\\{\\{[a-z,0-9,A-Z,_,.,(,)]+\\}\\}'
args_pattern = re.compile(regexp_str)


# 替换变量中的 {{}} 为配置变量
def replace_params(cur_params, origin) -> str:
    if type(origin) != str:
        return origin
    find_replace = args_pattern.findall(origin)
    for item in find_replace:
        key = item[2:len(item) - 2]
        new_value = find_value(cur_params, key)
        origin = origin.replace(item, str(new_value), 1)
    return origin


# 对一个字典里面的所有可替换变量进行替换
def replace_placeholder(cur_params, origin):
    if type(origin) == list:
        return replace_list(cur_params, origin)
    elif type(origin) == dict:
        return replace_dict(cur_params, origin)
    elif type(origin) == str:
        return replace_params(cur_params, origin)
    else:
        return origin


def replace_dict(cur_params, origin):
    for key in origin.keys():
        result = replace_placeholder(cur_params, origin[key])
        origin[key] = result
    return origin


def replace_list(cur_params, origin):
    if type(origin) != list:
        return
    result = []
    for item in origin:
        if type(item) == str:
            result.append(replace_params(cur_params, item))
        elif type(item) == dict:
            replace_dict(cur_params, item)
            result.append(item)
    return result


# 猜测变量在哪里，如果没有需要抛出异常！
def find_value(cur_params, key):
    if key.endswith(")"):
        return calculate(key)

    result = None
    # 这两个顺序不能颠倒！
    if cur_params is not None:
        value = find_by_path(cur_params, key)
        if value is not None:
            result = value

    if result is None:
        raise Exception(f'cannot find {key}, check your script please!')
    return result


# 返回有计算函数的结果
def calculate(key):
    if "now()" == key:
        return datetime.datetime.strftime(datetime.datetime.now(), '%Y%m%d%H%M%S')


def find_by_path(params, path):
    paths = path.split(".")
    result = None
    num = 1
    try:
        for sub_path in paths:
            if num == 1:
                result = params[sub_path]
                num = num + 1
            else:
                result = result[sub_path]
    except Exception as e:
        return None

    return result


# 将路径里面的 * 进行处理
# modify_path(r"D:\tmp\23*\*777\ff*ff.txt", os.path.sep)
# D:\tmp\234234234\4566777\fffffff.txt
def modify_path(path, sep):
    dirs = path.split(sep)
    path = ""
    for item in dirs:
        # 如果 * 在里面存在，则需要进行遍历
        if "*" in item:
            item = match_dir(path, item)
        if path == "":
            path = item
            continue
        path = f"{path}{sep}{item}"

    return path


# 匹配 * 的文件夹
def match_dir(path, dir_name):
    arr = dir_name.split("*")
    for item in os.listdir(path):
        match = True
        for pattern in arr:
            if pattern == '':
                continue
            if pattern not in item:
                match = False
                break
        if match:
            return item
    return ""


def read_file_content(path):
    with open(path, "r", encoding='utf-8') as file:
        result = file.readlines()
    return "".join(result)


def clear_file(path):
    with open(path, "w", encoding='utf-8') as file:
        file.write("")