#!/bin/bash

CORE_CASE_PATH=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

source ${CORE_CASE_PATH}/../basecfg.sh

if [ $ST_DEBUG -eq 1 ]; then
	ST_CORE_RUNTIME=5
else
	ST_CORE_RUNTIME=3600
fi

#=============================================================================#

cpu_single_core_test ()
{
	local load_arry=(60 70 80 90)

	echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] Single CPU core pressurization test ..."

	for load in "${load_arry[@]}"
	do
		for num in {0..5}
		do
			echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] test cpu$num ${ST_CORE_RUNTIME}s whith load ${load}% ..."
			bash ${ST_HB_PATH}/hb_bench.sh -c cpu -n $num -l $load -t $ST_CORE_RUNTIME
			echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] test cpu$num whith load ${load}% done\n"
		done
	done

	echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] Single CPU core pressurization test done !!!\n"
}

cpu_multi_core_test ()
{
	local load_arry=(60 70 80 90)

	echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] CPU multicore pressurization test ..."

	for load in "${load_arry[@]}"
	do
		echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] All CPU cores run ${ST_CORE_RUNTIME}s whith load ${load}% ..."
		bash ${ST_HB_PATH}/hb_bench.sh -c cpu -l $load -t $ST_CORE_RUNTIME
		echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] All CPU cores run whith load ${load}% done\n"
	done

	echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] CPU multicore pressurization test done !!!\n"
}

all_cores_test ()
{
	local load_arry=(50 60 70 80 90)

	echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] All cores concurrent pressure test ..."

	for load in "${load_arry[@]}"
	do
		echo -e "\n[$(date "+%Y-%m-%d %H:%M:%S")] test all cores ${ST_CORE_RUNTIME}s whith load ${load}% ..."
		bash ${ST_HB_PATH}/hb_bench.sh  -l $load -t $ST_CORE_RUNTIME
		echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] test all cores whith load ${load}% done\n"
	done

	echo -e "[$(date "+%Y-%m-%d %H:%M:%S")] All cores concurrent pressure test done !!!\n"
}



