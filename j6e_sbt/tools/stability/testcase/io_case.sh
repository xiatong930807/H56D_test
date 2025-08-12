#!/bin/bash

IO_CASE_PATH=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

source ${IO_CASE_PATH}/../basecfg.sh

if [ $ST_DEBUG -eq 1 ]; then
	ST_IO_TEST_TIMES=5
else
	ST_IO_TEST_TIMES=200
fi

ST_IO_SPEED_LOG=${ST_LOG_OUT_PATH}/io_rw_speed.log

#=============================================================================#

io_bench_test ()
{
    mkdir -p ${ST_LOG_OUT_PATH}

    echo "-----------------------io bench begin-----------------------" > $ST_IO_SPEED_LOG
    #Seq Write
    echo "Sequential Write"  >  ${ST_LOG_OUT_PATH}/io_swr.log
    echo "dd log:"  >>  ${ST_LOG_OUT_PATH}/io_swr.log
    dd if=/dev/zero of=/map/largefile bs=1M count=4096 oflag=direct &>>  ${ST_LOG_OUT_PATH}/io_swr.log

    echo -e "\n\nfio log:"  >>  ${ST_LOG_OUT_PATH}/io_swr.log
    fio -filename=/map/largefile -direct=1 -iodepth 1 -thread -rw=write -ioengine=psync -bs=1024k -size=10G -numjobs=1 -runtime=$ST_IO_TEST_TIMES -group_reporting -name=seq_100write_1024k 2>&1 >>  ${ST_LOG_OUT_PATH}/io_swr.log
    swr=`cat ${ST_LOG_OUT_PATH}/io_swr.log  | grep WRITE | awk '{print $2}' | awk -F "=" '{print $2}'`
    swr_result="Sequential Write(10GB): $swr"
    echo $swr_result >> $ST_IO_SPEED_LOG
    rm /map/largefile

    #Seq Read
    sleep 10
    echo "Sequential Read"  >  ${ST_LOG_OUT_PATH}/io_srd.log
    echo "dd log:"  >>  ${ST_LOG_OUT_PATH}/io_srd.log
    dd if=/dev/zero of=/map/largefile bs=1M count=4096 oflag=direct &>>  ${ST_LOG_OUT_PATH}/io_srd.log

    echo -e "\n\nfio log:"  >>  ${ST_LOG_OUT_PATH}/io_srd.log
    fio -filename=/map/largefile -direct=1 -iodepth 1 -thread -rw=read -ioengine=psync -bs=1024k -size=10G -numjobs=2 -runtime=$ST_IO_TEST_TIMES -group_reporting -name=seq_100read_1024k 2>&1 >>  ${ST_LOG_OUT_PATH}/io_srd.log
    srd=`cat ${ST_LOG_OUT_PATH}/io_srd.log  | grep READ | awk '{print $2}' | awk -F "=" '{print $2}'`
    srd_result="Sequential Read(10GB): $srd"
    echo $srd_result >> $ST_IO_SPEED_LOG
    rm /map/largefile

    #Random Write
    sleep 10
    echo "Random Write"  >  ${ST_LOG_OUT_PATH}/io_fwr.log
    echo "dd log:"  >>  ${ST_LOG_OUT_PATH}/io_fwr.log
    dd if=/dev/zero of=/map/largefile bs=1M count=4096 oflag=direct &>> ${ST_LOG_OUT_PATH}/io_fwr.log

    echo -e "\n\nfio log:"  >>  ${ST_LOG_OUT_PATH}/io_fwr.log
    fio -filename=/map/largefile -direct=1 -iodepth 1 -thread -rw=randwrite -ioengine=psync -bs=1024k -size=10G -numjobs=1 -runtime=$ST_IO_TEST_TIMES -group_reporting -name=random_write_4k 2>&1 >> ${ST_LOG_OUT_PATH}/io_fwr.log
    fwr=`cat ${ST_LOG_OUT_PATH}/io_fwr.log  | grep WRITE | awk '{print $2}' | awk -F "=" '{print $2}'`
    fwr_result="Random Write(10GB): $fwr"
    echo $fwr_result >> $ST_IO_SPEED_LOG
    rm /map/largefile

    #Random Read
    sleep 10
    echo "Random Read"  >  ${ST_LOG_OUT_PATH}/io_frd.log
    echo "dd log:"  >>  ${ST_LOG_OUT_PATH}/io_frd.log
    dd if=/dev/zero of=/map/largefile bs=1M count=4096 oflag=direct &>> ${ST_LOG_OUT_PATH}/io_frd.log

    echo -e "\n\nfio log:"  >>  ${ST_LOG_OUT_PATH}/io_frd.log
    fio -filename=/map/largefile -direct=1 -iodepth 1 -thread -rw=randread -ioengine=psync -bs=1024k -size=10G -numjobs=1 -runtime=$ST_IO_TEST_TIMES -group_reporting -name=random_read_4k 2>&1 >> ${ST_LOG_OUT_PATH}/io_frd.log
    frd=`cat ${ST_LOG_OUT_PATH}/io_frd.log  | grep READ | awk '{print $2}' | awk -F "=" '{print $2}'`
    frd_result="Random Read(10GB): $frd"
    echo $frd_result >> $ST_IO_SPEED_LOG
    rm -r /map/largefile

    echo "-----------------------io bench end-----------------------" >> $ST_IO_SPEED_LOG
    echo "" >> $ST_IO_SPEED_LOG

    sleep 2
    local io_log_path=${ST_LOG_PATH}/$(date "+%Y%m%d%H%M%S")_io
    mv ${ST_LOG_OUT_PATH}  ${io_log_path}
}

