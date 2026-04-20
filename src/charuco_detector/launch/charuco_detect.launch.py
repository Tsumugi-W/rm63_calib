import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    config = os.path.join(
        get_package_share_directory('charuco_detector'),
        'config', 'charuco_board.yaml')

    return LaunchDescription([
        Node(
            package='charuco_detector',
            executable='charuco_node',
            name='charuco_detector',
            parameters=[config],
            output='screen',
        ),
    ])
