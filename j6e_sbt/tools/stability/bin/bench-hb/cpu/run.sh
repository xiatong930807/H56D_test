#!/bin/bash

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PATH=$PATH:$SCRIPT_DIR/bin

source ${SCRIPT_DIR}/../../../basecfg.sh

run_core=$1
run_payload=$2
run_time=$3
run_core_num=$4

if [ x"$run_core" != x"" ]; then
	echo "$run_core" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
	if ! [ $? -eq 0 ] || [ $run_core -lt 1 ] || [ $run_core -gt 6 ]; then
		echo "Invalid run_core: $run_core, which should in [1, 6]"
		exit 1
	fi
fi

if [ x"$run_core_num" != x"" ]; then
	echo "$run_core_num" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
	if ! [ $? -eq 0 ] || [ $run_core_num -lt 0 ] || [ $run_core -gt 5 ]; then
		echo "Invalid run_core: $run_core_num, which should in [0, 5]"
		exit 1
	fi
fi

if [ x"$run_payload" != x"" ]; then
	echo "$run_payload" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
	if ! [ $? -eq 0 ] || [ $run_payload -lt 50 ] || [ $run_payload -gt 100 ]; then
		echo "Invalid run_payload: $run_payload, which should in [50, 100]"
		exit 1
	fi
fi

if [ x"$run_time" != x"" ]; then
	echo "$run_time" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
	if ! [ $? -eq 0 ] || [ $run_time -lt 1 ]; then
		echo "Invalid run_time: $run_time, which should be > 0"
		exit 1
	fi
fi

bash $SCRIPT_DIR/../monitor/monitor_cpu.sh -s &

touch $ST_HB_LOG_CPU_LOG

if [ x"$run_core_num" != x"" ] && [ $run_core -eq 1 ]; then
	# taskset -c $run_core_num cpuloadgen $run_core $run_payload $run_time >> $ST_HB_LOG_CPU_LOG &
	stress-ng --taskset $run_core_num --cpu $run_core --cpu-load $run_payload --timeout $run_time --log-file $ST_HB_LOG_CPU_LOG &
	sleep 1
	echo "CPU ${run_core_num} run ${run_time}s with load ${run_payload}%" > ${ST_HB_LOG_CPU_LOAD}_mpstat
	mpstat -P ${run_core_num} 1 $((${run_time} - 2)) >> ${ST_HB_LOG_CPU_LOAD}_mpstat &
else
	cpuloadgen $run_core $run_payload $run_time  >> $ST_HB_LOG_CPU_LOG &
fi

