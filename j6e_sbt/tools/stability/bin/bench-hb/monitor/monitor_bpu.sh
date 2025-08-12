#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

LOG_FILE="/sys/devices/system/bpu/ratio"

function get_bpu_load () {
    touch $ST_HB_LOG_BPU_LOAD
    truncate -s 0 $ST_HB_LOG_BPU_LOAD

    while true; do
        echo -n "$(date): " >> $ST_HB_LOG_BPU_LOAD
        echo -n "bpu load: " >> $ST_HB_LOG_BPU_LOAD
        cat $LOG_FILE >> $ST_HB_LOG_BPU_LOAD
        sleep 1
    done
}

function kill_benchmark () {
    ps -ef | grep bpu_os_test | grep -v grep | awk '{print $2}' | while read pid; do
        kill -9 $pid
    done
}

while getopts "se" opt; do
    case $opt in
        s)
            get_bpu_load
            ;;
        e)
            kill_benchmark
            ;;
        \?)
            exit 1
            ;;
    esac
done
