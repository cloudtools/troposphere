patches = [
    # Fixup to account for FilterGroup
    {
        "op": "add",
        "path": "/PropertyTypes/AWS::CodeBuild::Project.ProjectTriggers/Properties/FilterGroups/PrimitiveType",
        "value": "list",
    },
    # backward compatibility: spec 269.0.0 changed FilterGroups to Json and
    # dropped WebhookFilter, which the FilterGroups validator still requires
    {
        "op": "add",
        "path": "/PropertyTypes/AWS::CodeBuild::Project.WebhookFilter",
        "value": {
            "Documentation": "http://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-properties-codebuild-project-webhookfilter.html",
            "Properties": {
                "ExcludeMatchedPattern": {
                    "PrimitiveType": "Boolean",
                    "Required": False,
                },
                "Pattern": {
                    "PrimitiveType": "String",
                    "Required": True,
                },
                "Type": {
                    "PrimitiveType": "String",
                    "Required": True,
                },
            },
        },
    },
    # backward compatibility
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::CodeBuild::Project.CloudWatchLogsConfig",
        "path": "/PropertyTypes/AWS::CodeBuild::Project.CloudWatchLogs",
    },
    # backward compatibility
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CodeBuild::Project.LogsConfig/Properties/CloudWatchLogs/Type",
        "value": "CloudWatchLogs",
    },
    # backward compatibility
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::CodeBuild::Project.S3LogsConfig",
        "path": "/PropertyTypes/AWS::CodeBuild::Project.S3Logs",
    },
    # backward compatibility
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::CodeBuild::Project.LogsConfig/Properties/S3Logs/Type",
        "value": "S3Logs",
    },
]
