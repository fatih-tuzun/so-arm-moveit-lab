from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable
from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_demo_launch


def generate_launch_description():
    moveit_config = MoveItConfigsBuilder("so_arm100", package_name="so100_moveit_config").to_moveit_configs()
    demo = generate_demo_launch(moveit_config)
    # RViz/Qt calls setlocale() before rclcpp::init(), so in locales that use a
    # comma as decimal separator (e.g. tr_TR.UTF-8) rcl_yaml_param_parser reads
    # values such as 1.0 as strings and MoveIt's double parameters fail to load.
    # Force the C numeric locale for the whole demo so YAML floats parse the same
    # way for every node.
    return LaunchDescription(
        [
            SetEnvironmentVariable("LC_NUMERIC", "C"),
            *demo.entities,
        ]
    )
