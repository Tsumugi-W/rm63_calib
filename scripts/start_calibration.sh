#!/bin/bash
# RML63-B + Orbbec Gemini330 Eye-in-Hand 手眼标定一键启动脚本
# Usage: bash start_calibration.sh

GREEN='\033[1;32m'
CYAN='\033[1;36m'
YELLOW='\033[1;33m'
RESET='\033[0m'

cleanup() {
    echo -e "\n${YELLOW}[INFO] Shutting down all nodes...${RESET}"
    # Kill entire process group so all child processes die too
    kill -- -$$ 2>/dev/null
    wait 2>/dev/null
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
echo -e "${GREEN}[1/3] Starting arm (driver + MoveIt2)...${RESET}"
ros2 launch rm_bringup rm_63_bringup.launch.py &
sleep 5

# --- 2. Launch calibration (camera + charuco + handeye_server) ---
echo -e "${GREEN}[2/3] Starting calibration (camera + ChArUco + handeye_server)...${RESET}"
ros2 launch calibration_launch rm_63_handeye_calibrate.launch.py &
sleep 5

# --- 3. Launch rqt GUI separately (needs --force-discover for plugin registration) ---
echo -e "${GREEN}[3/3] Starting calibration GUI...${RESET}"
ros2 run easy_handeye2 rqt_calibrator.py --force-discover \
    --ros-args -r __node:=handeye_rqt_calibrator \
    -p name:=rml63_handeye \
    -p calibration_type:=eye_in_hand \
    -p tracking_base_frame:=camera_color_optical_frame \
    -p tracking_marker_frame:=charuco_board \
    -p robot_base_frame:=base_link \
    -p robot_effector_frame:=link6 &

echo ""
echo -e "${CYAN}========================================${RESET}"
echo -e "${CYAN}  All nodes launched. Ctrl+C to stop.${RESET}"
echo -e "${CYAN}========================================${RESET}"

wait
