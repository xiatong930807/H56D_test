#!/bin/bash

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

source ${SCRIPT_DIR}/../../../basecfg.sh

touch $ST_HB_LOG_GPU_LOG

glmark2-es2-drm --run-forever --winsys-options drm-device=/dev/dri/card0 --off-screen >> $ST_HB_LOG_GPU_LOG &
