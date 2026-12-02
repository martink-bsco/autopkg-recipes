#!/usr/local/autopkg/python
#
# Copyright 2026 Niels Højen,
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# Copied from github.com/nielshojen/autopkg-recipes (SharedProcessors) and
# modified: download base path updated to /download/common/, TLS verification
# re-enabled, error handling added.
"""See docstring for OBSBOTURLProvider class"""

import json
import re
import ssl
import urllib.error
import urllib.request

from autopkglib import Processor, ProcessorError

__all__ = ["OBSBOTURLProvider"]

BASE_URL = "https://resource-cdn.obsbothk.com/download/common/"
REMOTE_API_URL = "https://remo-api.obsbot.com/fms/v1/files/cdn/authorization"


class OBSBOTURLProvider(Processor):
    """Provides an authenticated download URL and version for an OBSBOT Center DMG."""

    input_variables = {
        "file": {
            "required": True,
            "description": "File name of the DMG to generate a URL for.",
        },
    }
    output_variables = {
        "version": {"description": "The version of the app."},
        "url": {"description": "Authenticated URL for the app."},
    }
    description = __doc__

    def get_authenticated_url(self):
        post_data = {"url": f"{BASE_URL}{self.env['file']}"}
        req = urllib.request.Request(
            REMOTE_API_URL,
            data=json.dumps(post_data).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            import certifi  # AutoPkg's Python ships without a system CA bundle

            ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ctx = ssl.create_default_context()
        try:
            with urllib.request.urlopen(req, timeout=30, context=ctx) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, ValueError) as err:
            raise ProcessorError(f"Could not get authenticated URL: {err}") from err
        if "url" not in result:
            raise ProcessorError(f"Unexpected authorization response: {result}")
        self.env["url"] = result["url"]

    def get_version(self):
        match = re.search(r"_(\d+(?:\.\d+)+)_release\.dmg$", self.env["file"])
        if not match:
            raise ProcessorError(f"Could not parse version from {self.env['file']}")
        return match.group(1)

    def main(self):
        self.get_authenticated_url()
        self.env["version"] = self.get_version()
        self.output(f"Version {self.env['version']}, URL {self.env['url']}")


if __name__ == "__main__":
    PROCESSOR = OBSBOTURLProvider()
    PROCESSOR.execute_shell()
