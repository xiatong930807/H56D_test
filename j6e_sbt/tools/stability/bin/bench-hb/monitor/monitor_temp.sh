#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

function get_temp () {
    touch $ST_HB_LOG_IC_TEMP
    truncate -s 0 $ST_HB_LOG_IC_TEMP

    while true; do
        pvt_cmn_pvtc1_t1=$(cat /sys/class/thermal/thermal_zone0/temp)
        pvt_cmn_pvtc1_t2=$(cat /sys/class/thermal/thermal_zone1/temp)
        pvt_mcu_pvtc1_t1=$(cat /sys/class/thermal/thermal_zone2/temp)
        pvt_mcu_pvtc1_t2=$(cat /sys/class/thermal/thermal_zone3/temp)
        pvt_bpu_pvtc1_t1=$(cat /sys/class/thermal/thermal_zone4/temp)
    
        echo -n "$(date): " >> $ST_HB_LOG_IC_TEMP
        echo "Temp: pvt_cmn_pvtc1_t1  pvt_cmn_pvtc1_t2  pvt_mcu_pvtc1_t1  pvt_mcu_pvtc1_t2  pvt_bpu_pvtc1_t1" >> $ST_HB_LOG_IC_TEMP

        echo -n "$(date): " >> $ST_HB_LOG_IC_TEMP
        echo "        $pvt_cmn_pvtc1_t1          $pvt_cmn_pvtc1_t2           $pvt_mcu_pvtc1_t1           $pvt_mcu_pvtc1_t2           $pvt_bpu_pvtc1_t1" >> $ST_HB_LOG_IC_TEMP

        sleep 1
    done
}

while getopts "s" opt; do
    case $opt in
        s)
            get_temp
            ;;
        \?)
            exit 1
            ;;
    esac
done
