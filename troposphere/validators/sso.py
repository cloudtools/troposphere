def validate_inline_policy(policy):
    """
    Property: PermissionSet.InlinePolicy
    """
    if isinstance(policy, (dict, str)):
        return policy
    raise TypeError("InlinePolicy must be a dict or JSON string")
