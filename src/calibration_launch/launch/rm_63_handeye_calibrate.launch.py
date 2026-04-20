"""
RML63-B + Orbbec Gemini 330 Eye-in-Hand Calibration Launch File
ChArUco board: 5x7, DICT_5X5_250, square=30mm, marker=22mm

Usage:
  1. First terminal:  ros2 launch rm_bringup rm_63_bringup.launch.py
  2. Second terminal: ros2 launch calibration_launch rm_63_handeye_calibrate.launch.py

This launch file starts:
  - Orbbec Gemini 330 camera driver
  - ChArUco board detector (publishes TF: camera_frame -> charuco_board)
  - easy_handeye2 calibration server + GUI
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    # ========================
    # 1. Orbbec Gemini 330 Camera
    # ========================
    orbbec_camera = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('orbbec_camera'),
                         'launch', 'gemini_330_series.launch.py')),
        launch_arguments={
            'camera_name': 'camera',
            'enable_color': 'true',
            'enable_depth': 'false',
            'color_width': '640',
            'color_height': '480',
            'color_fps': '30',
        }.items()
    )

    # ========================
    # 2. ChArUco Board Detector
    # ========================
    charuco_config = os.path.join(
        get_package_share_directory('charuco_detector'),
        'config', 'charuco_board.yaml')

    charuco_node = Node(
        package='charuco_detector',
        executable='charuco_node',
        name='charuco_detector',
        parameters=[charuco_config],
        output='screen',
    )

    # ========================
    # 3. easy_handeye2 Calibration
    # ========================
    # TF chain for Eye-in-Hand:
    #   base_link -> ... -> link6  (robot FK, from rm_driver)
    #   camera_color_optical_frame -> charuco_board  (from charuco_detector)
    #
    # easy_handeye2 solves: link6 -> camera_color_optical_frame

    handeye_calibrate = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('easy_handeye2'),
                         'launch', 'calibrate.launch.py')),
        launch_arguments={
            'name': 'rml63_handeye',
            'calibration_type': 'eye_in_hand',
            'robot_base_frame': 'base_link',
            'robot_effector_frame': 'link6',
            'tracking_base_frame': 'camera_color_optical_frame',
            'tracking_marker_frame': 'charuco_board',
        }.items()
    )

    return LaunchDescription([
        orbbec_camera,
        charuco_node,
        handeye_calibrate,
    ])
