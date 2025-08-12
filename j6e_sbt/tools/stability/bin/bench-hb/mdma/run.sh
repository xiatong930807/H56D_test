#!/bin/bash

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

loop_num=10000
# 32MB
test_size=0x2000000


echo "$1" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
if ! [ $? -eq 0 ] || [ $1 -lt 1 ] || [ $1 -gt 2147483647 ]; then
	echo "Invalid loop_num: $1, which should in [1, 2^31 - 1]"
	exit 1
fi
loop_num=$1

size_dec=$(printf "%d\n" $2)
echo "$size_dec" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
if ! [ $? -eq 0 ] || [ $size_dec -lt 1 ] || [ $size_dec -gt 2147483648 ]; then
	echo "Invalid test_size: $size_dec, which should in [1, 2G]"
	exit 1
fi
test_size=$2


touch $ST_HB_LOG_MDMA_LOG

hbmemTest --gtest_filter=MemPerformanceTest.test_hb_mem_dma_copy --loop_num="$loop_num" --test_size="$test_size" >> $ST_HB_LOG_MDMA_LOG &
