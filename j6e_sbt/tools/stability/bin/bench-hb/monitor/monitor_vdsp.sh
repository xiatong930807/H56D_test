#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

LOG_FILE="/log/dsp0/message"
PATTERN="flipstress0[[:space:]]+([0-9]+)[[:space:]]%"


function get_vdsp_load () {
    touch $ST_HB_LOG_VDSP_LOAD
    truncate -s 0 $ST_HB_LOG_VDSP_LOAD

    if [ "$(cat /sys/class/remoteproc/remoteproc1/state)" == 'running' ]; then
        echo 2 > /sys/class/misc/vdsp0/vdsp_ctrl/vdsp_loglevel
    fi

    tail -Fn0 "$LOG_FILE" | while read line ; do
        if [[ $line =~ ${PATTERN} ]]; then
            echo -n "$(date): " >> $ST_HB_LOG_VDSP_LOAD
            echo -n "vdsp load: " >> $ST_HB_LOG_VDSP_LOAD
            echo "${BASH_REMATCH[1]}" >> $ST_HB_LOG_VDSP_LOAD
        fi
    done
}

function kill_benchmark () {
    ps -ef | grep hbvdspTest | grep -v grep | awk '{print $2}' | while read pid; do
        kill $pid
    done
}

while getopts "se" opt; do
    case $opt in
        s)
            get_vdsp_load
            ;;
        e)
            kill_benchmark
            ;;
        \?)
            exit 1
            ;;
    esac
done
