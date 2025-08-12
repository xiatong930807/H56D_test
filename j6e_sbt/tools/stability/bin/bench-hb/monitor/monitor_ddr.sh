#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh


function get_ddr_bandwidth () {
    touch $ST_HB_LOG_DDR_BW
    truncate -s 0 $ST_HB_LOG_DDR_BW

    hrut_ddr -t all -p 1000000 -n 1 >> $ST_HB_LOG_DDR_BW &
}

while getopts "s" opt; do
    case $opt in
        s)
            get_ddr_bandwidth
            ;;
        \?)
            exit 1
            ;;
    esac
done
