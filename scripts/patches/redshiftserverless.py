patches = [
    {
        "op": "add",
        "path": "/ResourceTypes/AWS::RedshiftServerless::Workgroup/Properties/Workgroup",
        "value": {"Type": "Workgroup"},
    },
    # Spec 274.0.0 added ExpressConfiguration with its own (attribute-only)
    # Endpoint type, which collides with Workgroup.Endpoint. Keep the existing
    # type and rename the new one.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::RedshiftServerless::ExpressConfiguration.Endpoint",
        "path": "/PropertyTypes/AWS::RedshiftServerless::ExpressConfiguration.ExpressConfigurationEndpoint",
    },
]
