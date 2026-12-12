patches = [
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::MediaConnect::FlowOutput.Encryption",
        "path": "/PropertyTypes/AWS::MediaConnect::FlowOutput.FlowOutputEncryption",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::MediaConnect::FlowOutput/Properties/Encryption/Type",
        "value": "FlowOutputEncryption",
    },
    # Spec 273.0.0 added RtmpPushSettings to Flow, FlowSource and FlowOutput;
    # FlowOutput's differs from the other two, so give it a unique name.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::MediaConnect::FlowOutput.RtmpPushSettings",
        "path": "/PropertyTypes/AWS::MediaConnect::FlowOutput.FlowOutputRtmpPushSettings",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::MediaConnect::FlowOutput/Properties/RtmpPushSettings/Type",
        "value": "FlowOutputRtmpPushSettings",
    },
]
