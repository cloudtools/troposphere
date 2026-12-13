import json
import unittest

import yaml
from awacs.aws import Action, Allow, PolicyDocument, Statement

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

    def test_awacs_policy_document(self):
        policy = PolicyDocument(
            Version="2012-10-17",
            Statement=[
                Statement(
                    Effect=Allow,
                    Action=[Action("s3", "ListAllMyBuckets")],
                    Resource=["*"],
                )
            ],
        )
        self.assertEqual(
            self.permission_set(policy).to_dict()["Properties"]["InlinePolicy"],
            json.loads(policy.to_json()),
        )

    def test_invalid_json_string_is_rejected(self):
        with self.assertRaises(ValueError):
            self.permission_set("not json {")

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
