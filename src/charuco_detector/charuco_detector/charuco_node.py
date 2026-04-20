"""
ChArUco board detector node with TF publishing.

Detects a ChArUco board in camera images and publishes the board pose as a TF
transform from the camera optical frame to the board frame.

Designed for hand-eye calibration with easy_handeye2.

Parameters:
    squares_x        - number of chessboard squares in X (default 5)
    squares_y        - number of chessboard squares in Y (default 7)
    square_length    - chessboard square side length in meters (default 0.030)
    marker_length    - ArUco marker side length in meters (default 0.022)
    dictionary_id    - ArUco dictionary name (default DICT_5X5_250)
    image_topic      - image topic (default /camera/color/image_raw)
    camera_info_topic - camera info topic (default /camera/color/camera_info)
    camera_frame     - override camera optical frame (default: from camera_info)
    board_frame      - TF child frame name (default charuco_board)
    min_markers      - minimum markers to attempt pose estimation (default 4)
"""

import rclpy
import rclpy.node
from rclpy.qos import qos_profile_sensor_data
from cv_bridge import CvBridge
import numpy as np
import cv2
import tf_transformations
from sensor_msgs.msg import CameraInfo, Image
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster
from rcl_interfaces.msg import ParameterDescriptor, ParameterType


class CharucoDetectorNode(rclpy.node.Node):
    def __init__(self):
        super().__init__('charuco_detector')

        # Board geometry parameters
        self.declare_parameter('squares_x', 5,
            ParameterDescriptor(type=ParameterType.PARAMETER_INTEGER,
                                description='Number of chessboard squares in X'))
        self.declare_parameter('squares_y', 7,
            ParameterDescriptor(type=ParameterType.PARAMETER_INTEGER,
                                description='Number of chessboard squares in Y'))
        self.declare_parameter('square_length', 0.030,
            ParameterDescriptor(type=ParameterType.PARAMETER_DOUBLE,
                                description='Chessboard square side length (meters)'))
        self.declare_parameter('marker_length', 0.022,
            ParameterDescriptor(type=ParameterType.PARAMETER_DOUBLE,
                                description='ArUco marker side length (meters)'))
        self.declare_parameter('dictionary_id', 'DICT_5X5_250',
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING,
                                description='ArUco dictionary name'))

        # Topic parameters
        self.declare_parameter('image_topic', '/camera/color/image_raw',
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING))
        self.declare_parameter('camera_info_topic', '/camera/color/camera_info',
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING))

        # Frame parameters
        self.declare_parameter('camera_frame', '',
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING,
                                description='Override camera optical frame'))
        self.declare_parameter('board_frame', 'charuco_board',
            ParameterDescriptor(type=ParameterType.PARAMETER_STRING,
                                description='TF child frame for the board'))

        # Detection parameters
        self.declare_parameter('min_markers', 4,
            ParameterDescriptor(type=ParameterType.PARAMETER_INTEGER,
                                description='Minimum markers needed for pose estimation'))

        # Read parameters
        squares_x = self.get_parameter('squares_x').value
        squares_y = self.get_parameter('squares_y').value
        square_length = self.get_parameter('square_length').value
        marker_length = self.get_parameter('marker_length').value
        dict_name = self.get_parameter('dictionary_id').value
        image_topic = self.get_parameter('image_topic').value
        info_topic = self.get_parameter('camera_info_topic').value
        self.camera_frame = self.get_parameter('camera_frame').value
        self.board_frame = self.get_parameter('board_frame').value
        self.min_markers = self.get_parameter('min_markers').value

        # Setup ArUco dictionary and ChArUco board
        try:
            dict_id = cv2.aruco.__getattribute__(dict_name)
        except AttributeError:
            self.get_logger().fatal(f'Invalid dictionary: {dict_name}')
            valid = [s for s in dir(cv2.aruco) if s.startswith('DICT')]
            self.get_logger().fatal(f'Valid options: {valid}')
            raise SystemExit(1)

        self.aruco_dict = cv2.aruco.Dictionary_get(dict_id)
        self.aruco_params = cv2.aruco.DetectorParameters_create()
        self.board = cv2.aruco.CharucoBoard_create(
            squares_x, squares_y, square_length, marker_length, self.aruco_dict)

        self.get_logger().info(
            f'ChArUco board: {squares_x}x{squares_y}, '
            f'square={square_length*1000:.1f}mm, marker={marker_length*1000:.1f}mm, '
            f'dict={dict_name}')

        # Camera intrinsics (filled on first camera_info)
        self.intrinsic_mat = None
        self.distortion = None

        # TF broadcaster
        self.tf_broadcaster = TransformBroadcaster(self)
        self.bridge = CvBridge()

        # Subscriptions
        self.info_sub = self.create_subscription(
            CameraInfo, info_topic, self._info_cb, qos_profile_sensor_data)
        self.create_subscription(
            Image, image_topic, self._image_cb, qos_profile_sensor_data)

        self.get_logger().info('ChArUco detector ready, waiting for images...')

    def _info_cb(self, msg):
        self.info_msg = msg
        self.intrinsic_mat = np.reshape(np.array(msg.k), (3, 3))
        self.distortion = np.array(msg.d)
        self.destroy_subscription(self.info_sub)
        self.get_logger().info('Camera info received.')

    def _image_cb(self, msg):
        if self.intrinsic_mat is None:
            return

        gray = self.bridge.imgmsg_to_cv2(msg, desired_encoding='mono8')

        # Step 1: detect ArUco markers
        corners, ids, _ = cv2.aruco.detectMarkers(
            gray, self.aruco_dict, parameters=self.aruco_params)

        if ids is None or len(ids) < self.min_markers:
            return

        # Step 2: interpolate ChArUco corners
        ret, charuco_corners, charuco_ids = cv2.aruco.interpolateCornersCharuco(
            corners, ids, gray, self.board,
            cameraMatrix=self.intrinsic_mat,
            distCoeffs=self.distortion)

        if ret < 4:
            return

        # Step 3: estimate board pose
        success, rvec, tvec = cv2.aruco.estimatePoseCharucoBoard(
            charuco_corners, charuco_ids, self.board,
            self.intrinsic_mat, self.distortion,
            np.empty(1), np.empty(1))

        if not success:
            return

        # Step 4: publish TF
        frame_id = self.camera_frame if self.camera_frame else msg.header.frame_id
        if not frame_id:
            frame_id = self.info_msg.header.frame_id

        rot_matrix = np.eye(4)
        rot_matrix[0:3, 0:3] = cv2.Rodrigues(rvec)[0]
        quat = tf_transformations.quaternion_from_matrix(rot_matrix)

        t = TransformStamped()
        t.header.stamp = msg.header.stamp
        t.header.frame_id = frame_id
        t.child_frame_id = self.board_frame
        t.transform.translation.x = float(tvec[0][0])
        t.transform.translation.y = float(tvec[1][0])
        t.transform.translation.z = float(tvec[2][0])
        t.transform.rotation.x = float(quat[0])
        t.transform.rotation.y = float(quat[1])
        t.transform.rotation.z = float(quat[2])
        t.transform.rotation.w = float(quat[3])

        self.tf_broadcaster.sendTransform(t)


def main():
    rclpy.init()
    node = CharucoDetectorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
