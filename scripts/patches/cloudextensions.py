patches = [
    # ProfileEntry's Http and InterfaceDefaults types differ from Profile's
    # types of the same name; give the ProfileEntry types unique names.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::CloudExtensions::ProfileEntry.Http",
        "path": "/PropertyTypes/AWS::CloudExtensions::ProfileEntry.ProfileEntryHttp",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::CloudExtensions::ProfileEntry.InterfaceDefaults",
        "path": "/PropertyTypes/AWS::CloudExtensions::ProfileEntry.ProfileEntryInterfaceDefaults",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CloudExtensions::ProfileEntry.Inherited/Properties/InterfaceDefaults/Type",
        "value": "ProfileEntryInterfaceDefaults",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CloudExtensions::ProfileEntry.Interface/Properties/Http/Type",
        "value": "ProfileEntryHttp",
    },
]
