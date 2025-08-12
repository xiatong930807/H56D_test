#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

LOG_FILE="/map/chip/log"
PATTERN="^CPU  Load.*"

function get_cpu_load () {
    touch $ST_HB_LOG_CPU_LOAD
    truncate -s 0 $ST_HB_LOG_CPU_LOAD

    mkdir -p /map/chip
    touch /map/chip/log
    truncate -s 0 /map/chip/log
    chip_log_sample --cpu 1000 1000 --bpu 1000 1000 --temp 1000 1000 --sleep 1000 >> /map/chip/log &

    tail -fn0 "$LOG_FILE" | while read line ; do
        if [[ $line =~ ${PATTERN} ]]; then
            echo -n "$(date): " >> $ST_HB_LOG_CPU_LOAD
            echo -n "cpu load: " >> $ST_HB_LOG_CPU_LOAD
            echo "$line"|awk '{print $3}'| (read load_str; echo "${load_str#*:}") >> $ST_HB_LOG_CPU_LOAD
        fi
    done
}

function kill_benchmark () {
    ps -ef | grep cpuloadgen | grep -v grep | awk '{print $2}' | while read pid; do
        kill -9 $pid
    done
}

while getopts "se" opt; do
    case $opt in
        s)
            get_cpu_load
            ;;
        e)
            kill_benchmark
            ;;
        \?)
            exit 1
            ;;
    esac
done
