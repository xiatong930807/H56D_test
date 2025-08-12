#!/bin/bash

script_dir="NA"

cache_dir_name="cache"
src_dir_name="src"

cfg_file_name="cfg.txt"
perfetto_out_file_name="gpu_perfetto_out.trace"

gpu_data_producer_name="gpudataproducer"
tracebox_name="tracebox_64k"

sec_to_ms=1000
run_time_sec=17280
print_period=1

prepare()
{
	run_time_ms=17280
	# get run_time_sec, print_period
	while getopts "r:p:" arg
	do
		case $arg in
		r)
			run_time_sec=$OPTARG
			;;
		p)
			print_period=$OPTARG
			;;
		?)
			echo "unkonw argument"
			exit 1
		;;
		esac
	done

	echo "run time is set to ${run_time_sec} seconds."
	run_time_ms=$(expr $run_time_sec \* $sec_to_ms)

	echo "print period is set to $print_period seconds."

	# obtaion and enter shell script dir
	script_dir="$(cd "$(dirname "$0")" && pwd)"
	# prepare cfg file
	cp ${script_dir}/${src_dir_name}/${cfg_file_name} ${script_dir}/${cache_dir_name}/ >/dev/null 2>&1
	sed -i -e "\$aduration_ms: ${run_time_ms}" ${script_dir}/${cache_dir_name}/${cfg_file_name} >/dev/null 2>&1
}

run()
{
	${script_dir}/${src_dir_name}/${tracebox_name} traced >/dev/null 2>&1 &

	# This delay is necessary because traced must start before perfetto,
	# and since it is all background startup,
	# traced may start after perfetto, resulting in no data acquisition failure.
	echo "Initializing, please wait a moment."
	sleep 1

	${script_dir}/${src_dir_name}/${tracebox_name} perfetto \
						       --txt \
						       -c ${script_dir}/${cache_dir_name}/${cfg_file_name} \
						       -o ~/${perfetto_out_file_name} >/dev/null 2>&1 &
	${script_dir}/${src_dir_name}/${gpu_data_producer_name} "--print_period_sec=${print_period}" &

	sleep ${run_time_sec}
}

clean()
{
	killall ${gpu_data_producer_name} >/dev/null 2>&1 &
	killall ${tracebox_name} >/dev/null 2>&1 &
	rm ~/${perfetto_out_file_name} 2>&1 &
	echo "clean resources, exiting..."
	exit
}

main()
{
	# 1. prepare
	prepare $*
	# 2. run
	run
	# 3. clean
	clean
}

trap 'clean' INT

main $*