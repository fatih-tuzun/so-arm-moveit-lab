import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'so_arm_commander'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Fatih Tüzün',
    maintainer_email='tuzun.fatih.eng@gmail.com',
    description='Python commands for the SO-ARM100 using moveit_py',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "ready_home = so_arm_commander.ready_home:main"
        ],
    },
)
