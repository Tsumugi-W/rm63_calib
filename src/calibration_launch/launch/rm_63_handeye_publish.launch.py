"""
Publish the hand-eye calibration result as a static TF.

Usage (after calibration is saved):
  ros2 launch rm_bringup rm_63_handeye_publish.launch.py
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    handeye_publish = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('easy_handeye2'),
                         'launch', 'publish.launch.py')),
        launch_arguments={
            'name': 'rml63_handeye',
        }.items()
    )

    return LaunchDescription([
        handeye_publish,
    ])
