import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():
    moveit_cpp_yaml = os.path.join(
        get_package_share_directory('so_arm_commander'), 'config', 'moveit_cpp.yaml')
    ready_home_yaml = os.path.join(
        get_package_share_directory('so_arm_commander'), 'config', 'ready_home.yaml')

    moveit_config = (
        MoveItConfigsBuilder('so_arm100', package_name='so100_moveit_config')
        .moveit_cpp(file_path=moveit_cpp_yaml)
        .to_moveit_configs()
    )

    ready_home_node = Node(
        package='so_arm_commander',
        executable='ready_home',
        name='ready_home',
        output='screen',
        parameters=[moveit_config.to_dict(), ready_home_yaml],
    )

    return LaunchDescription([
        SetEnvironmentVariable('LC_NUMERIC', 'C'),
        ready_home_node,
    ])
