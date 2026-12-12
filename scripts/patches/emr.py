patches = [
    # backward compatibility - use KeyValue and MetricDimension from
    # the validation file rather than from the spec file.
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::EMR::Cluster.KeyValue",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::EMR::Cluster.MetricDimension",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::EMR::Step.KeyValue",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::EMR::InstanceGroupConfig.MetricDimension",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::Cluster.HadoopJarStepConfig/Properties/StepProperties/ItemType",
        "path": "/PropertyTypes/AWS::EMR::Cluster.HadoopJarStepConfig/Properties/StepProperties/PrimitiveItemType",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::Step.HadoopJarStepConfig/Properties/StepProperties/ItemType",
        "path": "/PropertyTypes/AWS::EMR::Step.HadoopJarStepConfig/Properties/StepProperties/PrimitiveItemType",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::Cluster.CloudWatchAlarmDefinition/Properties/Dimensions/ItemType",
        "path": "/PropertyTypes/AWS::EMR::Cluster.CloudWatchAlarmDefinition/Properties/Dimensions/PrimitiveItemType",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::InstanceGroupConfig.CloudWatchAlarmDefinition/Properties/Dimensions/ItemType",
        "path": "/PropertyTypes/AWS::EMR::InstanceGroupConfig.CloudWatchAlarmDefinition/Properties/Dimensions/PrimitiveItemType",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::Cluster.EbsBlockDeviceConfig",
        "path": "/PropertyTypes/AWS::EMR::Cluster.EbsBlockDeviceConfigs",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::Cluster.EbsConfiguration/Properties/EbsBlockDeviceConfigs/ItemType",
        "value": "EbsBlockDeviceConfigs",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::EMR::InstanceFleetConfig.EbsBlockDeviceConfig",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::InstanceFleetConfig.EbsConfiguration/Properties/EbsBlockDeviceConfigs/ItemType",
        "value": "EbsBlockDeviceConfigs",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::EMR::InstanceGroupConfig.EbsBlockDeviceConfig",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::InstanceGroupConfig.EbsConfiguration/Properties/EbsBlockDeviceConfigs/ItemType",
        "value": "EbsBlockDeviceConfigs",
    },
    {
        "op": "add",
        "path": "/PropertyTypes/AWS::EMR::Cluster.JobFlowInstancesConfig/Properties/TaskInstanceFleets",
        "value": {
            "ItemType": "InstanceFleetConfigProperty",
            "Required": False,
            "Type": "List",
        },
    },
    {
        "op": "add",
        "path": "/PropertyTypes/AWS::EMR::Cluster.JobFlowInstancesConfig/Properties/TaskInstanceGroup",
        "value": {
            "ItemType": "InstanceGroupConfigProperty",
            "Required": False,
            "Type": "List",
        },
    },
    # backward compatibility: spec 271.0.0 renamed Cluster.Configuration to
    # EMRConfiguration. Keep the public emr.Configuration class (and its
    # validators) and point every reference back at it.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::Cluster.EMRConfiguration",
        "path": "/PropertyTypes/AWS::EMR::Cluster.Configuration",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::Cluster.Configuration/Properties/Configurations/ItemType",
        "value": "Configuration",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::Cluster.InstanceGroupConfig/Properties/Configurations/ItemType",
        "value": "Configuration",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::Cluster.InstanceTypeConfig/Properties/Configurations/ItemType",
        "value": "Configuration",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::EMR::Cluster/Properties/Configurations/ItemType",
        "value": "Configuration",
    },
    # EMR Session adds a different Configuration property type. Preserve the
    # existing public emr.Configuration class and give Session its own type.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::EMR::Session.Configuration",
        "path": "/PropertyTypes/AWS::EMR::Session.SessionConfiguration",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::EMR::Session/Properties/EngineConfigurations/ItemType",
        "value": "SessionConfiguration",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::Session.SessionConfiguration/Properties/Configurations/ItemType",
        "value": "object",
    },
    # Break the recursive AppConfiguration reference so the generated class
    # does not refer to itself before it has been defined.
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::InstanceGroupConfig.AppConfiguration/Properties/Configurations/ItemType",
        "value": "object",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::EMR::InstanceFleetConfig.ApplicationConfiguration/Properties/Configurations/ItemType",
        "value": "object",
    },
]
