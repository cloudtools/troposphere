patches = [
    # IntegrationConfiguration.EnvironmentVariable differs from the App and
    # Environment types of the same name; give it a unique name.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::AmplifyGen3::IntegrationConfiguration.EnvironmentVariable",
        "path": "/PropertyTypes/AWS::AmplifyGen3::IntegrationConfiguration.IntegrationConfigurationEnvironmentVariable",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::AmplifyGen3::IntegrationConfiguration/Properties/EnvironmentVariables/ItemType",
        "value": "IntegrationConfigurationEnvironmentVariable",
    },
]
