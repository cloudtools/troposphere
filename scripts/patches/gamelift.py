patches = [
    {
        # Prefer ContainerFleet.LocationConfiguration over GameLift::Fleet.LocationConfiguration
        "op": "remove",
        "path": "/PropertyTypes/AWS::GameLift::Fleet.LocationConfiguration",
    },
    {
        # Prefer GameLift::ContainerFleet.ScalingPolicy over GameLift::Fleet.ScalingPolicy
        "op": "remove",
        "path": "/PropertyTypes/AWS::GameLift::ContainerFleet.ScalingPolicy",
    },
    # Spec 272.0.0 added GameSessionQueue with its own LogConfiguration
    # property type, which collides with ContainerFleet.LogConfiguration. Keep
    # ContainerFleet.LogConfiguration backward compatible and give the
    # GameSessionQueue type a unique name.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::GameLift::GameSessionQueue.LogConfiguration",
        "path": "/PropertyTypes/AWS::GameLift::GameSessionQueue.GameSessionQueueLogConfiguration",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::GameLift::GameSessionQueue/Properties/LogConfiguration/Type",
        "value": "GameSessionQueueLogConfiguration",
    },
]
