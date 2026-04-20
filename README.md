# RML63-B Hand-Eye Calibration

RML63-B 机械臂 + Orbbec Gemini 330 深度相机的 Eye-in-Hand 手眼标定工具。

## 硬件

| 设备 | 型号 |
|------|------|
| 机械臂 | RealMan RML63-B |
| 相机 | Orbbec Gemini 330 系列 |
| 标定板 | ChArUco 5x7, DICT_5X5_250, square=30mm, marker=22mm |
| 标定方式 | Eye-in-Hand (相机装在末端) |

## 依赖

- ROS2 Humble
- MoveIt2
- [ros2_rm_robot](https://github.com/RealManRobot/ros2_rm_robot/tree/humble) (机械臂驱动)
- [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2) (手眼标定框架)
- ros-humble-orbbec-camera (相机驱动)
- transforms3d, tf_transformations

## 安装

```bash
# 1. 确保 ros2_rm_robot 已编译在 ~/ros2_ws 中

# 2. 克隆 easy_handeye2 到工作空间
cd ~/ros2_ws/src
git clone https://github.com/marcoesposito1988/easy_handeye2.git

# 3. 把本仓库链接到工作空间
ln -s ~/project/rml63_handeye_calibration/src/charuco_detector ~/ros2_ws/src/
ln -s ~/project/rml63_handeye_calibration/src/calibration_launch ~/ros2_ws/src/

# 4. 安装系统依赖
sudo apt install ros-humble-orbbec-camera ros-humble-tf-transformations
pip3 install transforms3d

# 5. 编译
cd ~/ros2_ws
colcon build --packages-select easy_handeye2_msgs easy_handeye2 charuco_detector calibration_launch
source install/setup.bash
```

## 使用

### 一键启动

```bash
bash ~/project/rml63_handeye_calibration/scripts/start_calibration.sh
```

### 分步启动

```bash
# 终端 1: 启动机械臂
ros2 launch rm_bringup rm_63_bringup.launch.py

# 终端 2: 启动标定 (相机 + ChArUco检测 + 标定GUI)
ros2 launch calibration_launch rm_63_handeye_calibrate.launch.py
```

### 标定流程

1. 将 ChArUco 标定板固定在工作台上
2. 在 rqt GUI 中操作:
   - 用 MoveIt2 移动机械臂到不同姿态
   - 确保相机能看到标定板
   - 点击 **Take Sample** 采集 (建议 15-20 个不同姿态)
   - 点击 **Compute** 计算标定结果
   - 点击 **Save** 保存
3. 标定完成后, 使用结果:

```bash
ros2 launch calibration_launch rm_63_handeye_publish.launch.py
```

## 包结构

```
src/
  charuco_detector/     # ChArUco 标定板检测节点, 发布 TF
  calibration_launch/   # 标定启动文件
scripts/
  start_calibration.sh  # 一键启动脚本
```

## 配置

标定板参数在 `src/charuco_detector/config/charuco_board.yaml` 中修改:

```yaml
squares_x: 5           # 棋盘格 X 方向格数
squares_y: 7           # 棋盘格 Y 方向格数
square_length: 0.030   # 棋盘格边长 (米)
marker_length: 0.022   # ArUco marker 边长 (米)
dictionary_id: "DICT_5X5_250"
```

机械臂 IP 在 ros2_rm_robot 的 `rm_driver/config/rm_63_config.yaml` 中修改。
