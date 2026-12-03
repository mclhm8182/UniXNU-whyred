#!/bin/bash
# whyred 本地固件构建环境(绕过系统 sandbox 限制的手装工具链)
# 用法: source ./local-build-env.sh

export HOMEBREW_NO_AUTO_UPDATE=1
export HOMEBREW_NO_INSTALL_CLEANUP=1
export HOMEBREW_BOTTLE_DOMAIN=https://mirrors.ustc.edu.cn/homebrew-bottles

# 手装的 llvm/lld/zstd/llvm(brew 的 sandbox-exec 在这台机器被系统拒绝,
# 所以用 brew fetch + 手动解压 + install_name_tool 修路径)
export LLVM_HOME=/opt/homebrew/Cellar/llvm/23.1.6
export LLD_HOME=/opt/homebrew/Cellar/lld/23.1.6
export PATH="$LLD_HOME/bin:$LLVM_HOME/bin:/Users/tom/.workbuddy/binaries/python/versions/3.13.12/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export DYLD_LIBRARY_PATH="$LLVM_HOME/lib:$DYLD_LIBRARY_PATH"

# EDK2 需要的一些别名(部分脚本按无版本名查找)
export EDK_TOOLS_PATH="$PWD/uefi-whyred/Mu_Basecore/BaseTools"

echo "LLVM: $($LLVM_HOME/bin/clang --version 2>/dev/null | head -1)"
echo "lld-link: $($LLD_HOME/bin/lld-link --version 2>/dev/null | head -1)"
echo "objcopy: $($LLVM_HOME/bin/llvm-objcopy --version 2>/dev/null | head -1)"
