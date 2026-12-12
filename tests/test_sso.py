import json
import unittest

import yaml

from troposphere import Ref, Template
from troposphere.sso import PermissionSet


class TestPermissionSetInlinePolicy(unittest.TestCase):
    def permission_set(self, policy):
        return PermissionSet(
            "ExamplePermissionSet",
            InstanceArn="arn:aws:sso:::instance/ssoins-0123456789abcdef",
            Name="Example",
            InlinePolicy=policy,
        )

    def test_json_string_preserved_in_json_and_yaml(self):
        policy = json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": "s3:ListAllMyBuckets",
                        "Resource": "*",
                    }
                ],
            }
        )
        template = Template()
        template.add_resource(self.permission_set(policy))
        for document in [
            json.loads(template.to_json()),
            yaml.safe_load(template.to_yaml()),
        ]:
            self.assertEqual(
                document["Resources"]["ExamplePermissionSet"]["Properties"][
                    "InlinePolicy"
                ],
                policy,
            )

    def test_dictionary_remains_an_object(self):
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {"Effect": "Allow", "Action": "s3:ListAllMyBuckets", "Resource": "*"}
            ],
        }
        self.assertEqual(
            self.permission_set(policy).to_dict()["Properties"]["InlinePolicy"], policy
        )

    def test_intrinsic_reference_preserved(self):
        policy = Ref("InlinePolicyParameter")
        self.assertEqual(
            self.permission_set(policy).to_dict()["Properties"]["InlinePolicy"],
            policy.to_dict(),
        )

    def test_unsupported_types_are_rejected(self):
        for policy in [[], 1, True]:
            with self.subTest(policy=policy), self.assertRaises(TypeError):
                self.permission_set(policy)
