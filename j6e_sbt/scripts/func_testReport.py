# @Created at: 2025/02/08 11:12:52
# @Author: h-wuyipeng@voyah.com.cn
# @Desc: test report function
# encoding=utf-8

import sys
sys.path.append('..')
from interface.ssh_script import *
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import os

def draw_plt(lst_x, *args, title='CPU and Memory Usage Over Time', xlabel='Timestamp', ylabel='Usage (%)'):
    """ 
    以第一个参数lst_x为横轴, 剩下的不定长lst_y为纵轴, 用plt画折线图, 展示最大值/p99/均值等信息 
    *args传入的列表命名方式为: lst_***, 短横线后的字符用于标记纵轴 
    """
    if lst_x == []:
        return
    # 获取*args传入的参数转为字符串, 用于标记每个轴的纵坐标
    frame = inspect.currentframe()
    args_names = frame.f_back.f_locals
    param_names = [name for name, value in args_names.items() if value in args]

    plt.clf()
    fig, axs = plt.subplots(1, len(args), figsize=(10*len(args), 6))

    if len(args) == 1:
        axs = [axs]

    color = ['#1E90FF'] # 折线颜色, 多个值循环使用
    for i, lst_y in enumerate(args):
        lst_y = [float(y) for y in lst_y]
        max_y = np.max(lst_y)
        p99_y = np.percentile(lst_y, 99)
        mean_y = np.mean(lst_y)

        # 画折线
        axs[i].plot(lst_x, lst_y, color=color[i%len(color)], linewidth=1)
        # 标注最大值
        axs[i].scatter(np.argmax(lst_y), max_y, color='red', label=f'Max:  {max_y:.2f}')
        axs[i].text(np.argmax(lst_y), max_y, f'max:{max_y:.2f}', color='red', va='bottom', ha='right')
        # 标注p99
        p99_index = np.abs(lst_y-p99_y).argmin()
        axs[i].scatter(p99_index, p99_y, color='#FF8C00', label=f'p99:   {p99_y:.2f}')
        axs[i].text(p99_index, p99_y, f'p99:{p99_y:.2f}', color='#FF8C00', va='bottom', ha='left')
        # 标注均值
        axs[i].axhline(mean_y, color='green', linestyle='--', label=f'Mean: {mean_y:.2f}')
        axs[i].text(len(lst_y)-1, mean_y, f'mean:{mean_y:.2f}', color='green', va='bottom', ha='left')
        # x轴保留10个刻度
        axs[i].set_xticks(np.linspace(0, len(lst_x) - 1, num=10, dtype=int))
        axs[i].set_xticklabels([lst_x[int(i)] for i in np.linspace(0, len(lst_x)-1, num=10, dtype=int)], rotation=45, ha='center')
        axs[i].set_xlabel(xlabel)
        # y轴保留10个刻度
        axs[i].set_yticks(np.linspace(np.min(lst_y), np.max(lst_y), num=10))
        axs[i].set_ylabel(param_names[i].split('_', 1)[-1] + ' ' + ylabel)
        axs[i].legend()

    plt.suptitle(title)
    plt.tight_layout()

    return plt   

def draw_dag_top_plt(full_name, png_name):
    
    adas_top_log = os.path.join(args['test_version_data'], 'top_all_time_2024-08-26_01_35_45.log')
    lst_ts, lst_cpu, lst_mem = list(), list(), list()
    with open(adas_top_log, 'r') as f:
        log_data = f.readlines()
        for line in log_data:
            if full_name in line:
                lst_ts.append(line.split()[0])
                lst_cpu.append(line.split()[9])
                lst_mem.append(line.split()[10])
        # 确保三个列表长度一致
        min_length = min(len(lst_ts), len(lst_cpu), len(lst_mem))
        lst_ts = lst_ts[:min_length]
        lst_cpu = lst_cpu[:min_length]
        lst_mem = lst_mem[:min_length] 
    plt = draw_plt(lst_ts, lst_cpu, lst_mem, title='CPU and Memory Usage Over Time', xlabel='Timestamp', ylabel='Usage (%)')
    if plt is not None:
        plt.savefig(os.path.join(args['test_version_data'], f'{png_name}.png'))
        lst_cpu = [float(n) for n in lst_cpu]
        lst_mem = [float(n) for n in lst_mem]
        p99_cpu = np.percentile(lst_cpu, 99)
        p99_mem = np.percentile(lst_mem, 99)
    return plt, p99_cpu, p99_mem
    
