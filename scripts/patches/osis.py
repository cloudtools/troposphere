patches = [
    # Spec 271.0.0 added PipelineEndpoint with its own VpcOptions property
    # type, which collides with Pipeline.VpcOptions. Keep Pipeline.VpcOptions
    # backward compatible and give the PipelineEndpoint type a unique name.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::OSIS::PipelineEndpoint.VpcOptions",
        "path": "/PropertyTypes/AWS::OSIS::PipelineEndpoint.PipelineEndpointVpcOptions",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::OSIS::PipelineEndpoint/Properties/VpcOptions/Type",
        "value": "PipelineEndpointVpcOptions",
    },
]
