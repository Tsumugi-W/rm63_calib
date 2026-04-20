#!/bin/bash
# RML63-B + Orbbec Gemini330 Eye-in-Hand 手眼标定一键启动脚本
# Usage: bash start_calibration.sh

set -e

GREEN='\033[1;32m'
CYAN='\033[1;36m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

PIDS=()

cleanup() {
    echo -e "\n${YELLOW}[INFO] Shutting down...${RESET}"
    for pid in "${PIDS[@]}"; do
        kill -INT "$pid" 2>/dev/null && wait "$pid" 2>/dev/null
    done
    echo -e "${GREEN}[INFO] All nodes stopped.${RESET}"
    exit 0
}
trap cleanup SIGINT SIGTERM

source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

echo -e "${CYAN}========================================${RESET}"
echo -e "${CYAN}  RML63-B Hand-Eye Calibration${RESET}"
echo -e "${CYAN}  ChArUco 5x7 | DICT_5X5_250${RESET}"
echo -e "${CYAN}  square=30mm  marker=22mm${RESET}"
echo -e "${CYAN}========================================${RESET}"
echo ""

# --- 1. Launch arm ---
echo -e "${GREEN}[1/2] Starting arm (driver + MoveIt2)...${RESET}"
ros2 launch rm_bringup rm_63_bringup.launch.py &
PIDS+=($!)
sleep 3

# --- 2. Launch calibration (camera + charuco + easy_handeye2) ---
echo -e "${GREEN}[2/2] Starting calibration (camera + ChArUco + GUI)...${RESET}"
ros2 launch calibration_launch rm_63_handeye_calibrate.launch.py &
PIDS+=($!)

echo ""
echo -e "${CYAN}========================================${RESET}"
echo -e "${CYAN}  All nodes launched. Ctrl+C to stop.${RESET}"
echo -e "${CYAN}========================================${RESET}"

wait
