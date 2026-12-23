#!/usr/bin/env python3

import time

from moveit.planning import MoveItPy
import rclpy
from rclpy.logging import get_logger


def main(args=None):
    rclpy.init(args=args)
    logger = get_logger('ready_home')
    logger.info('ready home started')
    robot = MoveItPy(node_name='ready_home')
    time.sleep(1.0)  # wait for controller action servers to be discovered
    arm = robot.get_planning_component('arm')
    arm.set_start_state_to_current_state()
    arm.set_goal_state(configuration_name='ready')
    plan_result = arm.plan()
    if plan_result:
        logger.info('Planning succeeded, executing')
        robot.execute(plan_result.trajectory, controllers=[])
    else:
        logger.error('Planning failed')
    robot.shutdown()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
