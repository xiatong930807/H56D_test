#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PATH=$PATH:$SCRIPT_DIR/bin

function kill_benchmark () {
    ps -ef | grep fma_calculation | grep -v grep | awk '{print $2}' | while read pid; do
        kill -9 $pid
    done
    ps -ef | grep glmark2-es2-drm | grep -v grep | awk '{print $2}' | while read pid; do
        kill -9 $pid
    done
    ps -ef | grep run_glmark2.sh | grep -v grep | awk '{print $2}' | while read pid; do
        kill -9 $pid
    done
}

while getopts "e" opt; do
    case $opt in
        e)
            kill_benchmark
            ;;
        \?)
            exit 1
            ;;
    esac
done
