#!/bin/bash

CUR_PATH=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

source ${CUR_PATH}/../../basecfg.sh

#=============================================================================#
usage ()
{
	echo "
Usage: `basename $1` <options>

Options:
    -h                  print this help message
    -c [core_name]      set test core, eg: cpu bpu codec vdsp gpu
                        if not set, test all cores
    -n [core_num]       set the number of CPU cores to run within the range of [0,5]

    -t [run_time]       set the runtime in seconds, greater than 0
    -l [load]           set the load for each core,
                        the load range of cpu core is [50,100]
                        the load range of bpu core is [5,100]
                        the load range of vdsp core is [10,100]
    -o                  collect logs

"
	exit 0
}

test_all ()
{
	echo "Test All Cores:"
	cd ${ST_HB_BPU_PATH}   && bash run.sh -r $test_load &
	cd ${ST_HB_CPU_PATH}   && bash run.sh 6 $test_load $test_time &
#	cd ${ST_HB_CODEC_PATH} && bash run.sh $test_time $test_time &
	cd ${ST_HB_VDSP_PATH}  && bash run.sh $test_time $test_load &
#	cd ${ST_HB_GPU_PATH}   && bash run.sh &

	sleep $(($test_time + 1))
}

test_cpu ()
{
	echo "Test CPU:"

	if [ x"$test_core_num" == x"" ]; then
		if [ x"$test_load" == x"" ] && [ x"$test_time" == x"" ]; then
			echo "Set all CPUs to run with 100% load continuously"
			cd ${ST_HB_CPU_PATH} && bash run.sh &
		else
			echo "Test all CPUs ${test_time}s run with load ${test_load}%"
			cd ${ST_HB_CPU_PATH} && bash run.sh 6 $test_load $test_time &
		fi
	else
		echo "test CPU$test_core_num ${test_time}s with load ${test_load}%"
		cd ${ST_HB_CPU_PATH} && bash run.sh 1 $test_load $test_time $test_core_num &
	fi

	if [ x"$test_time" != x"" ]; then
		sleep $(($test_time + 1))
	fi
}

test_bpu ()
{
	echo "Test BPU:"

	if [ x"$test_load" == x"" ]; then
		echo "Set BPU to run with 100% load continuously"
		cd ${ST_HB_BPU_PATH} && bash run.sh -r 100 &
	else
		echo "test BPU with load ${test_load}%"
		cd ${ST_HB_BPU_PATH} && bash run.sh -r $test_load &
	fi

	if [ x"$test_time" != x"" ]; then
		sleep $(($test_time + 1))
	fi
}

test_codec ()
{
	echo "Test Codec:"

	echo "Test codec, jpu and vpu run ${test_time}s"
	cd ${ST_HB_CODEC_PATH} && bash run.sh $test_time $test_time &

	sleep $(($test_time + 1))
}

test_vdsp ()
{
	echo "Test VDSP:"

	if [ x"$test_load" == x"" ] && [ x"$test_time" == x"" ]; then
		echo "Test VDSP 1 hours with load 100%"
		cd ${ST_HB_VDSP_PATH} && bash run.sh 3600 100 &
		sleep 3601
	else
		echo "test vdsp ${test_time}s with load ${test_load}s"
		cd ${ST_HB_VDSP_PATH} && bash run.sh $test_time $test_load &

		sleep $(($test_time + 1))
	fi
}

test_gpu ()
{
	echo "Test GPU:"
	cd ${ST_HB_GPU_PATH} && bash run.sh &

	if [ x"$test_time" != x"" ]; then
		sleep $(($test_time + 1))
	fi
}

output_log ()
{
	local o_core=
	local o_load=
	local o_time=
	local o_date=$(date "+%Y%m%d%H%M%S")
	local log_path=

	if [ x"$test_core" == x"" ]; then
		o_core=all
	else
		o_core=$test_core

		if [ "$test_core" == "cpu" ]; then
			if [ x"$test_core_num" == x"" ]; then
				o_core=allcpu
			else
				o_core=cpu$test_core_num
			fi
		fi
	fi

	if [ x"$test_load" == x"" ]; then
		o_load=XX
	else
		o_load=$test_load
	fi

	if [ x"$test_time" == x"" ]; then
		o_time=XS
	else
		o_time=$test_time
	fi

	log_path=${ST_LOG_PATH}/${o_date}_${o_core}_l${o_load}_t${o_time}

	if [ -d /log/pstore ] && [ $(ls -A /log/pstore/ | wc -l) -ne 0 ]; then
		mkdir -p ${ST_LOG_PSTORE}
		mv /log/pstore/*  ${ST_LOG_PSTORE}/
	fi

	if [ -d /log/coredump ] && [ $(ls -A /log/coredump/ | wc -l) -ne 0 ]; then
		mkdir -p ${ST_LOG_COREDUMP}
		mv /log/coredump/*  ${ST_LOG_COREDUMP}/
	fi

	sync
	mv $ST_LOG_OUT_PATH  $log_path
	sync
}

#=============================================================================#
# default test all cores and run 1 hours
test_core=""
test_core_num=
test_load=
test_time=


# Process command line...
while [ $# -gt 0 ]; do
	case $1 in
		-h)
			usage $0
			;;
		-c)
			shift
			test_core=$1
			shift
			;;
		-t)
			shift
			test_time=$1
			shift
			;;
		-l)
			shift
			test_load=$1
			shift
			;;
		-n)
			shift
			test_core_num=$1
			shift
			;;
		-o)
			output_log
			exit 0
			;;
		*)
			copy="$copy $1"
			shift
			;;
	esac
done


bash $ST_HB_MONITOR_PATH/monitor.sh -s

if [ x"$test_core" == x"" ]; then
	test_all $test_load $test_time
else
	case $test_core in
		cpu)
			test_cpu
			;;
		bpu)
			test_bpu
			;;
		codec)
			test_codec
			;;
		vdsp)
			test_vdsp
			;;
		gpu)
			test_gpu
			;;
		*)
			echo "Invalid test core !!!!"
			echo
			bash $ST_HB_MONITOR_PATH/monitor.sh -e
			usage $0
			;;
	esac
fi

if [ x"$test_time" != x"" ]; then
	bash $ST_HB_MONITOR_PATH/monitor.sh -e
	sleep 3
	output_log
fi

