#!/bin/bash

REPORT_CASE_PATH=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

source ${REPORT_CASE_PATH}/../basecfg.sh


REPORT_LOG_PATH=$ST_LOG_PATH

test_report ()
{
    local test_report_log=${REPORT_LOG_PATH}/test_report_$(date "+%Y%m%d%H%M%S")

    touch $test_report_log
    echo -e "###  Stablity Test Report  ###\n\n"  >  $test_report_log

    ls -d ${REPORT_LOG_PATH}/*/ | while read test_log; do
        dir=$(basename $test_log)
        echo "$dir"
        IFS='_' read -r -a tmp <<< "$dir"
        case ${tmp[1]} in
            cpu*)
                echo "${tmp[1]} ${tmp[2]:1}"
                if [ -d $test_log/pstore ] || [ -d $test_log/coredump ]; then
                    ret=NG
                else
                    ret=PASS
                fi
                echo -e "testcase: ${tmp[1]}    load: ${tmp[2]:1}%   result: $ret\n" >> $test_report_log
                ;;
            allcpu)
                echo "${tmp[1]} ${tmp[2]:1}"
                if [ -d $test_log/pstore ] || [ -d $test_log/coredump ]; then
                    ret=NG
                else
                    ret=PASS
                fi
                echo -e "testcase: ${tmp[1]}  load: ${tmp[2]:1}%   result: $ret\n" >> $test_report_log
                ;;
            all)
                echo "${tmp[1]} ${tmp[2]:1}"
                if [ -d $test_log/pstore ] || [ -d $test_log/coredump ]; then
                    ret=NG
                else
                    ret=PASS
                fi
                echo -e "testcase: ${tmp[1]}     load: ${tmp[2]:1}%   result: $ret\n" >> $test_report_log
                ;;
            ddr)
                echo "${tmp[1]} ---"
                if [ -d $test_log/pstore ] || [ -d $test_log/coredump ]; then
                    ret=NG
                else
                    ret=PASS
                fi
                echo -e "testcase: ${tmp[1]}     result: $ret\n" >> $test_report_log
                ;;
            io)
                echo "${tmp[1]} ---"
                if [ -d $test_log/pstore ] || [ -d $test_log/coredump ]; then
                    ret=NG
                else
                    ret=PASS
                fi
                echo -e "testcase: ${tmp[1]}      result: $ret\n" >> $test_report_log
                ;;
            *)
                echo "-------"
                ;;
        esac
    done
}
