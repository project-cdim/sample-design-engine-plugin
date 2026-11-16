# Copyright (C) 2026 NEC Corporation.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
#  under the License.
"""Common tool module for path utilities"""

import os


def run_dir(file=""):
    """Return the file path of '' directory

    Args:
        file (string): File name
    Returns:
        string: File path of the 'layoutdesign directory
    """

    if file == "":
        return os.path.abspath(os.path.join(os.path.dirname(__file__), os.path.pardir))
    else:
        return os.path.abspath(os.path.join(os.path.dirname(__file__), os.path.pardir)) + "/" + file


def tests_dir(file=""):
    """Return the file path of 'tests' directory

    Args:
        file (string): File name
    Returns:
        string: file path of the 'tests' directory
    """

    if file == "":
        return os.path.abspath(os.path.join(os.path.dirname(__file__), os.path.pardir)) + "/tests"
    else:
        return os.path.abspath(os.path.join(os.path.dirname(__file__), os.path.pardir)) + "/tests/" + file
