patches = [
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::CloudWatch::Alarm.Dimension",
        "path": "/PropertyTypes/AWS::CloudWatch::Alarm.MetricDimension",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::CloudWatch::Alarm/Properties/Dimensions/ItemType",
        "value": "MetricDimension",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CloudWatch::Alarm.Metric/Properties/Dimensions/ItemType",
        "value": "MetricDimension",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::CloudWatch::AnomalyDetector.Dimension",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::CloudWatch::AnomalyDetector/Properties/Dimensions/ItemType",
        "value": "MetricDimension",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CloudWatch::AnomalyDetector.Metric/Properties/Dimensions/ItemType",
        "value": "MetricDimension",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CloudWatch::AnomalyDetector.SingleMetricAnomalyDetector/Properties/Dimensions/ItemType",
        "value": "MetricDimension",
    },
    # Spec 272.0.0 added Alert with its own Rule property type, which collides
    # with AlarmMuteRule.Rule. Keep AlarmMuteRule.Rule backward compatible and
    # give the Alert type a unique name.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::CloudWatch::Alert.Rule",
        "path": "/PropertyTypes/AWS::CloudWatch::Alert.AlertRule",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::CloudWatch::Alert/Properties/Rule/Type",
        "value": "AlertRule",
    },
]
