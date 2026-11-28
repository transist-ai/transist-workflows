#!/usr/bin/env python3
"""Default package binding: managed verification needs a project adapter."""

import json


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "status": "failed",
                "diagnostic": "Package a verifier before selecting managed mode.",
            }
        )
    )
