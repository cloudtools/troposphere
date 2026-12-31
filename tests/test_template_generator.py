import copy
import json
import unittest

import pytest

from troposphere import (
    AWSObject,
    Cidr,
    Equals,
    FindInMap,
    GetAZs,
    If,
    Output,
    Ref,
    Split,
    Tag,
    Tags,
    Template,
    cloudformation,
)
from troposphere.s3 import Bucket
from troposphere.template_generator import (
    ResourceTypeNotDefined,
    ResourceTypeNotFound,
    TemplateGenerator,
)


class TestTemplateGenerator(unittest.TestCase):
    def test_resource_type_not_defined(self):
        template_json = json.loads("""
        {
          "Resources": {
            "Foo": {
            }
          }
        }
        """)
        with self.assertRaises(ResourceTypeNotDefined) as context:
            TemplateGenerator(template_json)
        self.assertEqual("ResourceType not defined for Foo", str(context.exception))
        self.assertEqual("Foo", context.exception.resource)

    def test_unknown_resource_type(self):
        template_json = json.loads("""
        {
          "Resources": {
            "Foo": {
              "Type": "Some::Unknown::Type"
            }
          }
        }
        """)
        with self.assertRaises(ResourceTypeNotFound) as context:
            TemplateGenerator(template_json)
        self.assertEqual(
            "ResourceType not found for Some::Unknown::Type - Foo",
            str(context.exception),
        )
        self.assertEqual("Foo", context.exception.resource)
        self.assertEqual("Some::Unknown::Type", context.exception.resource_type)

    def test_preserve_rules(self):
        template = {
            "Parameters": {
                "Stage": {"Type": "String"},
                "Size": {"Type": "String"},
            },
            "Rules": {
                "ValidStage": {
                    "Assertions": [
                        {
                            "Assert": {
                                "Fn::Contains": [["dev", "prod"], {"Ref": "Stage"}]
                            },
                            "AssertDescription": "Choose dev or prod",
                        }
                    ]
                },
                "ProductionSize": {
                    "RuleCondition": {"Fn::Equals": [{"Ref": "Stage"}, "prod"]},
                    "Assertions": [
                        {
                            "Assert": {"Fn::Equals": [{"Ref": "Size"}, "large"]},
                            "AssertDescription": "Production requires a large instance",
                        }
                    ],
                },
            },
            "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}},
        }
        generated = TemplateGenerator(template)
        self.assertEqual(generated.to_dict(), template)

    def test_find_in_map_default_value(self):
        for default in ("fallback", {"Ref": "AWS::Region"}):
            with self.subTest(default=default):
                template = {
                    "Mappings": {"Sizes": {"prod": {"Queue": "large"}}},
                    "Resources": {
                        "Queue": {
                            "Type": "AWS::SQS::Queue",
                            "Properties": {
                                "QueueName": {
                                    "Fn::FindInMap": [
                                        "Sizes",
                                        "dev",
                                        "Queue",
                                        {"DefaultValue": default},
                                    ]
                                }
                            },
                        }
                    },
                }
                generated = TemplateGenerator(template)
                self.assertIsInstance(generated.resources["Queue"].QueueName, FindInMap)
                self.assertEqual(generated.to_dict(), template)

    def test_update_replace_policy(self):
        resources = {
            "Archive": {
                "Type": "AWS::S3::Bucket",
                "DeletionPolicy": "Delete",
                "UpdateReplacePolicy": "Retain",
            },
            "Data": {
                "Type": "AWS::EC2::Volume",
                "Properties": {"AvailabilityZone": "us-east-1a", "Size": 10},
                "UpdateReplacePolicy": "Snapshot",
            },
            "Logs": {"Type": "AWS::S3::Bucket", "DeletionPolicy": "Retain"},
        }
        generated = TemplateGenerator({"Resources": resources}).to_dict()
        self.assertDictEqual(resources, generated["Resources"])

    def _web_acl_template(self, statement):
        visibility = {
            "CloudWatchMetricsEnabled": True,
            "MetricName": "Example",
            "SampledRequestsEnabled": False,
        }
        rule = {
            "Name": "ExampleRule",
            "Priority": 0,
            "Action": {"Block": {}},
            "Statement": statement,
            "VisibilityConfig": dict(visibility, MetricName="ExampleRule"),
        }
        acl = {
            "Type": "AWS::WAFv2::WebACL",
            "Properties": {
                "DefaultAction": {"Allow": {}},
                "Scope": "REGIONAL",
                "Rules": [rule],
                "VisibilityConfig": visibility,
            },
        }
        return {"Resources": {"ExampleACL": acl}}

    def test_wafv2_statement(self):
        label = {"LabelMatchStatement": {"Key": "first", "Scope": "LABEL"}}
        template = self._web_acl_template(label)
        self.assertDictEqual(TemplateGenerator(template).to_dict(), template)

    def test_wafv2_nested_statements(self):
        first = {"LabelMatchStatement": {"Key": "first", "Scope": "LABEL"}}
        second = {"LabelMatchStatement": {"Key": "second", "Scope": "LABEL"}}
        statements = [first, {"NotStatement": {"Statement": second}}]
        template = self._web_acl_template({"AndStatement": {"Statements": statements}})
        self.assertDictEqual(TemplateGenerator(template).to_dict(), template)

    def test_wafv2_invalid_statements(self):
        label = {"LabelMatchStatement": {"Key": "first", "Scope": "LABEL"}}
        for invalid in ([label], [label, "invalid"]):
            with self.subTest(statements=invalid), self.assertRaises(TypeError):
                template = self._web_acl_template(
                    {"OrStatement": {"Statements": invalid}}
                )
                TemplateGenerator(template)

    def test_custom_resource_override(self):
        """
        Ensures that a custom member can be defined.
        """
        template = Template()
        template.add_resource(MyCustomResource("foo", Foo="bar", ServiceToken="baz"))
        generated = TemplateGenerator(
            json.loads(template.to_json()), CustomMembers=[MyCustomResource]
        )

        # validated that the templates are equal to each other
        self.assertDictEqual(template.to_dict(), generated.to_dict())
        foo = generated.resources["foo"]
        self.assertTrue(isinstance(foo, MyCustomResource))

    def test_custom_resource_type(self):
        """
        Ensures that a custom resource type is implicitly defined.
        """
        template = Template()
        template.add_resource(MyCustomResource("foo", Foo="bar", ServiceToken="baz"))
        generated = TemplateGenerator(json.loads(template.to_json()))

        # validated that the templates are equal to each other
        self.assertDictEqual(template.to_dict(), generated.to_dict())
        foo = generated.resources["foo"]
        self.assertFalse(isinstance(foo, MyCustomResource))

    def test_macro_resource(self):
        """
        Ensures that a custom member can be defined.
        """
        template = Template()
        template.add_resource(MyMacroResource("foo", Foo="bar"))
        generated = TemplateGenerator(
            json.loads(template.to_json()), CustomMembers=[MyMacroResource]
        )

        # validated that the templates are equal to each other
        self.assertDictEqual(template.to_dict(), generated.to_dict())
        foo = generated.resources["foo"]
        self.assertTrue(isinstance(foo, MyMacroResource))
        self.assertEqual("bar", foo.Foo)

    def test_no_nested_name(self):
        """
        Prevent regression for  ensuring no nested Name (Issue #977)
        """
        template_json = json.loads("""
        {
          "AWSTemplateFormatVersion": "2010-09-09",
          "Description": "Description",
          "Outputs": {
            "TestOutput": {
              "Description": "ARN for TestData",
              "Export": {
                "Name": {"Fn::Sub": "${AWS::StackName}-TestOutput"}
              },
              "Value": {"Ref": "TestPolicy"}
            }
          }
        }
        """)

        d = TemplateGenerator(template_json).to_dict()
        name = d["Outputs"]["TestOutput"]["Export"]["Name"]
        self.assertIn("Fn::Sub", name)

    def test_list_functions(self):
        """
        Ensures that list functions are handled properly..
        """
        template = Template()
        template.add_resource(
            MyListResource(
                "foo",
                AZs=GetAZs(""),
                Cidr=Cidr("192.168.0.0/24", "6", "5"),
                Split=Split(",", "a,b,c"),
            )
        )
        generated = TemplateGenerator(
            json.loads(template.to_json()), CustomMembers=[MyListResource]
        )

        # validated that the templates are equal to each other
        self.assertDictEqual(template.to_dict(), generated.to_dict())

        # Further validate the list types are correct
        generated_azs = generated.resources["foo"].properties["AZs"]
        assert isinstance(generated_azs, GetAZs)
        generated_cidr = generated.resources["foo"].properties["Cidr"]
        assert isinstance(generated_cidr, Cidr)
        generated_split = generated.resources["foo"].properties["Split"]
        assert isinstance(generated_split, Split)

    def test_list_function_in_literal_list(self):
        """
        Ensures a list function written inside a list keeps that list.
        """
        template = Template()
        template.add_resource(
            MyListResource("foo", AZs=[], Cidr=[], Split=[Split(",", "a,b,c")])
        )
        generated = TemplateGenerator(
            json.loads(template.to_json()), CustomMembers=[MyListResource]
        )
        self.assertDictEqual(template.to_dict(), generated.to_dict())
        generated_split = generated.resources["foo"].properties["Split"]
        assert isinstance(generated_split, list)
        assert isinstance(generated_split[0], Split)


class MyCustomResource(AWSObject):
    resource_type = "Custom::Resource"

    props = {
        "Foo": (str, True),
        "ServiceToken": (str, True),
    }


class MyMacroResource(AWSObject):
    resource_type = "Some::Special::Resource"

    props = {
        "Foo": (str, True),
    }


class MyListResource(AWSObject):
    resource_type = "Some::Special::Resource"

    props = {
        "AZs": ([str], True),
        "Cidr": ([str], True),
        "Split": ([str], True),
    }


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(1, id="integer"),
        pytest.param(1.5, id="float"),
        pytest.param(False, id="boolean"),
        pytest.param(["example"], id="list"),
        pytest.param({"Kind": "example"}, id="mapping"),
        pytest.param("Custom::MetadataOnly", id="custom-type-string"),
        pytest.param("example", id="ordinary-string"),
    ],
)
def test_resource_metadata_type_field(value):
    metadata = {"Type": value, "Note": "ordinary metadata"}
    original = {
        "Resources": {"Bucket": {"Type": "AWS::S3::Bucket", "Metadata": metadata}}
    }
    native = Template()
    native.add_resource(Bucket("Bucket", Metadata=copy.deepcopy(metadata)))
    assert native.to_dict() == original

    source = copy.deepcopy(original)
    generated = TemplateGenerator(source)
    assert generated.to_dict() == original
    assert source == original


def test_nested_metadata_is_not_a_resource():
    metadata = {
        "Details": {
            "Type": "Custom::MetadataOnly",
            "Properties": {"ServiceToken": "metadata-only"},
            "Note": "this is data, not a resource declaration",
        }
    }
    native = Template()
    native.add_resource(Bucket("Bucket", Metadata=metadata))
    original = native.to_dict()
    assert TemplateGenerator(copy.deepcopy(original)).to_dict() == original


def test_metadata_intrinsics_are_preserved():
    original = {
        "Parameters": {"Owner": {"Type": "String"}},
        "Resources": {
            "Bucket": {
                "Type": "AWS::S3::Bucket",
                "Metadata": {"Type": {"Ref": "Owner"}},
            }
        },
    }
    assert TemplateGenerator(copy.deepcopy(original)).to_dict() == original


def test_custom_resource_declarations_are_still_imported():
    original = {
        "Resources": {
            "Widget": {
                "Type": "Custom::Widget",
                "Properties": {
                    "ServiceToken": "arn:aws:lambda:us-east-1:123456789012:function:example"
                },
            }
        }
    }
    assert TemplateGenerator(copy.deepcopy(original)).to_dict() == original


@pytest.mark.parametrize(
    "resource,error",
    [
        ({"Type": "AWS::Unknown::Example"}, ResourceTypeNotFound),
        ({"Properties": {}}, ResourceTypeNotDefined),
    ],
)
def test_invalid_resource_declarations_are_still_rejected(resource, error):
    with pytest.raises(error):
        TemplateGenerator({"Resources": {"Invalid": resource}})


def test_type_field_in_mapping_is_plain_data():
    mapping = {"Example": {"Type": "Custom::Data"}}
    native = Template()
    native.add_mapping("Values", copy.deepcopy(mapping))
    native.add_resource(Bucket("Bucket"))
    native.add_output(
        Output("SelectedType", Value=FindInMap("Values", "Example", "Type"))
    )
    original = native.to_dict()
    assert TemplateGenerator(copy.deepcopy(original)).to_dict() == original


def test_type_field_in_custom_resource_properties_is_plain_data():
    class Widget(cloudformation.AWSCustomObject):
        resource_type = "Custom::Widget"

    native = Template()
    native.add_resource(
        Widget(
            "Widget",
            ServiceToken="arn:aws:lambda:us-east-1:123456789012:function:example",
            Data={"Type": "Custom::Data", "Note": "ordinary custom properties"},
        )
    )
    original = native.to_dict()
    assert TemplateGenerator(copy.deepcopy(original)).to_dict() == original


def test_conditional_tag():
    native = Template()
    native.add_condition("IsProd", Equals("a", "a"))
    native.add_resource(
        Bucket(
            "Bucket",
            Tags=Tags(
                {"Team": "payments"},
                If("IsProd", Tag("Backup", "daily"), Ref("AWS::NoValue")),
            ),
        )
    )
    original = native.to_dict()
    assert TemplateGenerator(copy.deepcopy(original)).to_dict() == original


if __name__ == "__main__":
    unittest.main()
