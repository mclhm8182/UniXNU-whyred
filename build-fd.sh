#!/bin/bash
# 本地构建 whyred 的 UEFI FD（SILICIUM_UEFI.fd），不依赖 GitHub。
# 用法: ./build-fd.sh [RELEASE|DEBUG]
set -e
WS=/Users/tom/WorkBuddy/2026-11-14-16-47-55
W=$WS/uefi-whyred
TARGET=${1:-RELEASE}
[ $# -gt 0 ] && shift
LLVM_HOME=/opt/homebrew/Cellar/llvm/23.1.6
LLD_HOME=/opt/homebrew/Cellar/lld/23.1.6
PY=/Users/tom/.workbuddy/binaries/python/versions/3.13.12/bin/python3

export WORKSPACE=$W
export PACKAGES_PATH="$W:$W/Platforms/Xiaomi:$W/Mu_Basecore:$W/Common/Mu:$W/Common/Mu_OEM_Sample:$W/Silicon/Silicium:$W/Silicon/Qualcomm:$W/Silicium-ACPI:$WS/UniXNU/package:$WS/UniXNU/drivers/DarwinBoot"
export EDK_TOOLS_PATH=$W/Mu_Basecore/BaseTools
export CONF_PATH=$W/Conf
export PYTHON_COMMAND=$PY
export CLANG_BIN=$WS/.toolchain/
export PATH="$LLD_HOME/bin:$LLVM_HOME/bin:$EDK_TOOLS_PATH/BinWrappers/PosixLike:$EDK_TOOLS_PATH/Source/C/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"

cd $W
build -p Platforms/Xiaomi/whyredPkg/whyred.dsc -a AARCH64 -t CLANGPDB -b $TARGET -D FD_BASE=0x9FC00000 -D FD_SIZE=0x300000 -D FD_BLOCKS=768 -D ENABLE_SECUREBOOT=0 "$@"
