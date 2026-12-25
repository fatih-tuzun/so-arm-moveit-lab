# SO-ARM100 MoveIt Lab
This repository documents my learning process with MoveIt 2 and ros2_control on a simulated SO-ARM100 robot arm.
The goal is to build a real 6-joint robot arm (SO-101) and control it with ROS 2.

## Status
- [x] MoveIt 2 + ros2_control demo running with mock hardware
- [x] Plan & Execute for `arm` and `gripper` groups
- [x] Named states: home, ready, open, closed
- [x] Python control with moveit_py
- [x] Named-state sequence loaded from YAML, validated before moving, tested with fault injection
- [ ] Real hardware (SO-101, STS3215 servos)

## Environment
- Ubuntu 24.04, ROS 2 Jazzy, MoveIt 2

## Run
```bash
source /opt/ros/jazzy/setup.bash
cd ~/so_arm_ws
colcon build --symlink-install --packages-select so100_moveit_config
source install/setup.bash
ros2 launch so100_moveit_config demo.launch.py

# Optional: save the output to a timestamped log file for debugging
ros2 launch so100_moveit_config demo.launch.py 2>&1 | tee demo_$(date +%H%M).log
```

## What I fixed
- Enabled acceleration limits in `joint_limits.yaml` (the TOTG stage needs them to compute timing).
- Added `action_ns: follow_joint_trajectory` and `default: true` to `moveit_controllers.yaml` so MoveIt can find the arm controller.
- Changed the gripper controller type to `GripperCommand` to match the action the controller provides.
- Set `allow_nonzero_velocity_at_trajectory_end` to `false` for safety.

## Credits
- Robot model and meshes: SO-ARM100 by TheRobotStudio (not included in this repo)


## Known issues
- Mesh paths in the URDF are absolute and point to my machine. To run it, clone SO-ARM100 into `src/` and update the paths.
