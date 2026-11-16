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
"""config file schema"""

config = {
    "type": "object",
    "required": ["layout_apply"],
    "properties": {
        "log": {
            "type": ["object", "null"],
            "properties": {
                "logging_level": {
                    "type": "string",
                    "enum": ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
                },
                "log_dir": {
                    "type": "string",
                },
                "file": {
                    "type": "string",
                },
                "file_body": {
                    "type": "string",
                },
                "max_bytes": {
                    "type": "integer",
                    "minimum": 0,
                },
                "backup_files": {
                    "type": "integer",
                    "minimum": 0,
                },
            },
        },
        "layout_apply": {
            "type": "object",
            "required": ["uri"],
            "properties": {
                "uri": {
                    "type": "string",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 0,
                },
            },
        },
    },
}
