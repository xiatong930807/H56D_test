#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

JPU_LOG_FILE="/sys/kernel/debug/jpu/loading"
VPU_LOG_FILE="/sys/kernel/debug/vpu/loading"


function get_jpu_load () {
    echo -n "$(date): " >> $ST_HB_LOG_JPU_LOAD
    echo -n "jpu load: " >> $ST_HB_LOG_JPU_LOAD
    cat $JPU_LOG_FILE >> $ST_HB_LOG_JPU_LOAD
}

function get_vpu_load () {
    echo -n "$(date): " >> $ST_HB_LOG_VPU_LOAD
    echo -n "vpu load: " >> $ST_HB_LOG_VPU_LOAD
    cat $VPU_LOG_FILE >> $ST_HB_LOG_VPU_LOAD
}

function get_codec_load () {
    touch $ST_HB_LOG_JPU_LOAD $ST_HB_LOG_VPU_LOAD

    truncate -s 0 $ST_HB_LOG_JPU_LOAD
    truncate -s 0 $ST_HB_LOG_VPU_LOAD
    while true; do
        get_jpu_load
        get_vpu_load
        sleep 1
    done
}

function kill_benchmark () {
    ps -ef | grep multimedia_test | grep -v grep | awk '{print $2}' | while read pid; do
        echo "kill -9 $pid"
        kill -9 $pid
    done
}

while getopts "se" opt; do
    case $opt in
        s)
            get_codec_load
            ;;
        e)
            kill_benchmark
            ;;
        \?)
            exit 1
            ;;
    esac
done
