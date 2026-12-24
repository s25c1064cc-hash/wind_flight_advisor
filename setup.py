# SPDX-FileCopyrightText: 2026 Kenshin Taniguchi
# SPDX-License-Identifier: BSD-3-Clause

from setuptools import find_packages, setup

package_name = 'wind_flight_advisor'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Kenshin Taniguchi',
    maintainer_email='s25c1064cc@chibatech.ac.jp',
    description='Wind component, density altitude, and flight suitability advisor.',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'wind_advisor = wind_flight_advisor.advisor_node:main',
        ],
    },
)