#!/usr/bin/env python3
import rclpy
from rclpy.logging import get_logger


def main(args=None):
    rclpy.init(args=args)
    set_logger = get_logger('ready_home')
    set_logger.info('ready home started')
    rclpy.shutdown()

    if __name__ == '__main__':
        main()
