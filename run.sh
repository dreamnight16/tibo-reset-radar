#!/usr/bin/env bash
# Tibo 重置雷达 · macOS / Linux 启动脚本
set -e
cd "$(dirname "$0")"
exec python3 -m app.main "$@"
