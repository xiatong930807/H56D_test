#!/bin/bash

MEM_CASE_PATH=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

source ${MEM_CASE_PATH}/../basecfg.sh

if [ $ST_DEBUG -eq 1 ]; then
	ST_DDR_TEST_MEM=1
	ST_DDR_TEST_TIMES=5
else
	ST_DDR_TEST_MEM=10
	ST_DDR_TEST_TIMES=3600
fi

#=============================================================================#

ddr_integrity_test ()
{
	mkdir -p ${ST_LOG_OUT_PATH}

	echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] DDR integrity test ..."

	memtester $ST_DDR_TEST_MEM $ST_DDR_TEST_TIMES >> $ST_MEM_DDR_INTEGRITY_LOG

	echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] DDR integrity test done !!!\n"

    sleep 2
    local ddr_log_path=${ST_LOG_PATH}/$(date "+%Y%m%d%H%M%S")_ddr
    mv ${ST_LOG_OUT_PATH}  ${ddr_log_path}
}

