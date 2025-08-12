#!/bin/bash

source ./basecfg.sh

source $ST_CASE_PATH/core_case.sh
source $ST_CASE_PATH/mem_case.sh
source $ST_CASE_PATH/io_case.sh
source $ST_CASE_PATH/test_report.sh

ST_CASE_ALL=(
#   test_func               description
    "cpu_single_core_test   ;single cpu core test"
    "cpu_multi_core_test    ;multi cpu cores test"
    "all_cores_test         ;all cores test, include cpu bpu vdsp and so on"
    "ddr_integrity_test     ;test ddr integrity"
    "io_bench_test          ;IO read/write test"
)

ST_CASE_MIN=(
#   test_func               description
    "cpu_single_core_test   ;single cpu core test"
    "cpu_multi_core_test    ;multi cpu cores test"
    "all_cores_test         ;all cores test, include cpu bpu vdsp and so on"
    "ddr_integrity_test     ;test ddr integrity"
    "io_bench_test          ;IO read/write test"
)

max_case_num=${#ST_CASE_ALL[@]}

##=======================================================================##
echo_testcase()
{
    for index in "${!ST_CASE_ALL[@]}"; do
        test_case=${ST_CASE_ALL[$index]}
        IFS=';' read -r -a line <<< "$test_case"
        printf "\t%s\t%s\n" "$index" "${line[1]}"
    done
    echo -e "\n\n"
}

usage ()
{
	echo "
Usage: `basename $1` [options]

Options:
    -h             print this help message
    -m             Minimum subset testing
    -s [case_num]  Select test case, which should in [0, $(($max_case_num - 1))]
"
    echo_testcase

	exit 0
}

all_case_test ()
{
    for index in "${!ST_CASE_ALL[@]}"; do
        test_case=${ST_CASE_ALL[$index]}
        IFS=';' read -r -a line <<< "$test_case"
        test_func=${line[0]}
        $test_func
    done
}

min_subset_test ()
{
    for index in "${!ST_CASE_MIN[@]}"; do
        test_case=${ST_CASE_MIN[$index]}
        IFS=';' read -r -a line <<< "$test_case"
        test_func=${line[0]}
        $test_func
    done
}

case_num_check ()
{
    local case_num=$1

    if [ x"$case_num" != x"" ]; then
        echo "$case_num" | [ -n "`sed -n '/^[0-9][0-9]*$/p'`" ]
        if ! [ $? -eq 0 ] || [ $case_num -lt 0 ] || [ $case_num -ge $max_case_num ]; then
            echo "Invalid case_num: $case_num, which should in [0, $(($max_case_num - 1))]"
            exit 1
        fi
    fi
}

single_case_test ()
{
    local case_num=$1
    local test_case=

    if [ x"$case_num" == x"" ]; then
        echo -e "\nSupport test:"
        echo_testcase

        read -ep "Select the test[0...$(($max_case_num - 1))]:" case_num 
    fi
    case_num_check $case_num

    test_case=${ST_CASE_ALL[$case_num]}
    IFS=';' read -r -a line <<< "$test_case"
    test_func=${line[0]}
    $test_func
}


##=======================================================================##

if [ $# -eq 0 ]; then
    all_case_test
elif [ "$1" == "-m" ]; then
    min_subset_test
elif [ "$1" == "-s" ]; then
    single_case_test $2
else
    usage $0
fi

test_report
