from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable
from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_moveit_rviz_launch


def generate_launch_description():
    moveit_config = MoveItConfigsBuilder("so_arm100", package_name="so100_moveit_config").to_moveit_configs()
    rviz = generate_moveit_rviz_launch(moveit_config)
    # Qt changes the numeric locale before ROS parameters are parsed. In locales
    # such as tr_TR.UTF-8 (decimal comma) this makes rcl_yaml_param_parser read
    # floats like 1.0 as strings and MoveIt's double parameters are rejected.
    return LaunchDescription(
        [
            SetEnvironmentVariable("LC_NUMERIC", "C"),
            *rviz.entities,
        ]
    )
