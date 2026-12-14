import unittest

from troposphere import codebuild, emr, resiliencehub, wafv2
from troposphere.template_generator import TemplateGenerator

VISIBILITY = {
    "CloudWatchMetricsEnabled": True,
    "MetricName": "Example",
    "SampledRequestsEnabled": False,
}


def resource(resource_type, properties):
    return {"Resources": {"Example": {"Type": resource_type, "Properties": properties}}}


class TestImportType(unittest.TestCase):
    """Properties whose validators declare @import_type are rebuilt on import."""

    def round_trip(self, template):
        generated = TemplateGenerator(template)
        self.assertEqual(generated.to_dict(), template)
        return generated.resources["Example"]

    def test_mapping_of_types(self):
        failure = {"RpoInSecs": 60, "RtoInSecs": 60}
        policy = self.round_trip(
            resource(
                "AWS::ResilienceHub::ResiliencyPolicy",
                {
                    "PolicyName": "Example",
                    "Tier": "Critical",
                    "Policy": {"AZ": failure, "Hardware": failure, "Software": failure},
                },
            )
        )
        self.assertIsInstance(policy.Policy["AZ"], resiliencehub.FailurePolicy)

    def test_mapping_of_types_wafv2(self):
        acl = self.round_trip(
            resource(
                "AWS::WAFv2::WebACL",
                {
                    "DefaultAction": {"Allow": {}},
                    "Scope": "REGIONAL",
                    "VisibilityConfig": VISIBILITY,
                    "CustomResponseBodies": {
                        "Blocked": {"Content": "denied", "ContentType": "TEXT_PLAIN"}
                    },
                },
            )
        )
        self.assertIsInstance(
            acl.CustomResponseBodies["Blocked"], wafv2.CustomResponseBody
        )

    def test_list_of_lists(self):
        triggers = {
            "Webhook": True,
            "FilterGroups": [
                [{"Type": "EVENT", "Pattern": "PUSH"}],
                [
                    {"Type": "EVENT", "Pattern": "PULL_REQUEST_CREATED"},
                    {"Type": "BASE_REF", "Pattern": "^refs/heads/main$"},
                ],
            ],
        }
        project = self.round_trip(
            resource(
                "AWS::CodeBuild::Project",
                {
                    "Artifacts": {"Type": "NO_ARTIFACTS"},
                    "Environment": {
                        "ComputeType": "BUILD_GENERAL1_SMALL",
                        "Image": "aws/codebuild/standard:7.0",
                        "Type": "LINUX_CONTAINER",
                    },
                    "ServiceRole": "arn:aws:iam::123456789012:role/Example",
                    "Source": {
                        "Type": "GITHUB",
                        "Location": "https://github.com/example/repo",
                    },
                    "Triggers": triggers,
                },
            )
        )
        hook = project.Triggers.FilterGroups[1][1]
        self.assertIsInstance(hook, codebuild.WebhookFilter)

    def test_nested_list(self):
        cluster = self.round_trip(
            resource(
                "AWS::EMR::Cluster",
                {
                    "Instances": {},
                    "JobFlowRole": "EMR_EC2_DefaultRole",
                    "Name": "Example",
                    "ReleaseLabel": "emr-7.0.0",
                    "ServiceRole": "EMR_DefaultRole",
                    "Configurations": [
                        {
                            "Classification": "hadoop-env",
                            "Configurations": [
                                {
                                    "Classification": "export",
                                    "ConfigurationProperties": {"JAVA_HOME": "/usr"},
                                }
                            ],
                        }
                    ],
                },
            )
        )
        inner = cluster.Configurations[0].Configurations[0]
        self.assertIsInstance(inner, emr.Configuration)

    def test_intrinsic_values_pass_through(self):
        statement = {
            "Fn::If": [
                "UseLabel",
                {"LabelMatchStatement": {"Key": "k", "Scope": "LABEL"}},
                {"Ref": "AWS::NoValue"},
            ]
        }
        template = resource(
            "AWS::WAFv2::WebACL",
            {
                "DefaultAction": {"Allow": {}},
                "Scope": "REGIONAL",
                "VisibilityConfig": VISIBILITY,
                "Rules": [
                    {
                        "Name": "Example",
                        "Priority": 0,
                        "Action": {"Block": {}},
                        "Statement": statement,
                        "VisibilityConfig": VISIBILITY,
                    }
                ],
            },
        )
        template["Conditions"] = {"UseLabel": {"Fn::Equals": ["a", "a"]}}
        self.round_trip(template)

    def test_malformed_values_still_rejected(self):
        template = resource(
            "AWS::ResilienceHub::ResiliencyPolicy",
            {"PolicyName": "Example", "Tier": "Critical", "Policy": {"AZ": "fast"}},
        )
        with self.assertRaises(ValueError):
            TemplateGenerator(template)
