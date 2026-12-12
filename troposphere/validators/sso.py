# Copyright (c) 2012-2026, Mark Peek <mark@peek.org>
# All rights reserved.
#
# See LICENSE file for full license.


import json

from ..compat import policytypes


def validate_inline_policy(policy):
    """
    Property: PermissionSet.InlinePolicy
    """
    if isinstance(policy, str):
        json.loads(policy)
        return policy
    if isinstance(policy, policytypes):
        return policy
    raise TypeError(
        f"InlinePolicy must be a JSON string or one of {policytypes}, "
        f"not {type(policy)}"
    )
