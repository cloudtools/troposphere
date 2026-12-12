patches = [
    # Spec 273.0.0 added ImageBuilder.AgentAccessConfig, which collides with
    # Stack.AgentAccessConfig. Keep the existing type and rename the new one.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::AppStream::ImageBuilder.AgentAccessConfig",
        "path": "/PropertyTypes/AWS::AppStream::ImageBuilder.ImageBuilderAgentAccessConfig",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::AppStream::ImageBuilder/Properties/AgentAccessConfig/Type",
        "value": "ImageBuilderAgentAccessConfig",
    },
]
