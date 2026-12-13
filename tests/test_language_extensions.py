import unittest

from troposphere import AWSHelperFn, Parameter, Template
from troposphere.sqs import Queue
from troposphere.template_generator import TemplateGenerator


class TestServerless(unittest.TestCase):
    def test_transform(self):
        t = Template()
        t.set_version("2010-09-09")
        t.set_transform("AWS::LanguageExtensions")

        self.assertEqual(
            t.to_dict(),
            {
                "AWSTemplateFormatVersion": "2010-09-09",
                "Transform": "AWS::LanguageExtensions",
                "Resources": {},
            },
        )

    def test_length_function(self):
        class Length(AWSHelperFn):
            def __init__(self, data: object) -> None:
                self.data = {"Fn::Length": data}

        t = Template()
        t.set_version("2010-09-09")
        t.set_transform("AWS::LanguageExtensions")

        queue_list = t.add_parameter(Parameter("QueueList", Type="CommaDelimitedList"))
        queue_name = t.add_parameter(
            Parameter(
                "QueueNameParam", Description="Name for your SQS queue", Type="String"
            )
        )

        t.add_resource(
            Queue(
                "Queue",
                QueueName=queue_name.ref(),
                DelaySeconds=Length(queue_list.ref()),
            )
        )

        self.assertEqual(
            t.to_dict(),
            {
                "AWSTemplateFormatVersion": "2010-09-09",
                "Transform": "AWS::LanguageExtensions",
                "Parameters": {
                    "QueueList": {"Type": "CommaDelimitedList"},
                    "QueueNameParam": {
                        "Description": "Name for your SQS queue",
                        "Type": "String",
                    },
                },
                "Resources": {
                    "Queue": {
                        "Type": "AWS::SQS::Queue",
                        "Properties": {
                            "QueueName": {"Ref": "QueueNameParam"},
                            "DelaySeconds": {"Fn::Length": {"Ref": "QueueList"}},
                        },
                    }
                },
            },
        )


class TestToJsonString(unittest.TestCase):
    def test_dashboard_body(self):
        for body in (
            '{"widgets":[]}',
            {"Fn::ToJsonString": {"widgets": []}},
            {
                "Fn::ToJsonString": {
                    "widgets": [
                        {"type": "text", "properties": {"markdown": {"Ref": "Message"}}}
                    ]
                }
            },
        ):
            with self.subTest(body=body):
                source = {
                    "Transform": "AWS::LanguageExtensions",
                    "Parameters": {"Message": {"Type": "String"}},
                    "Resources": {
                        "Board": {
                            "Type": "AWS::CloudWatch::Dashboard",
                            "Properties": {"DashboardBody": body},
                        }
                    },
                }
                self.assertEqual(TemplateGenerator(source).to_dict(), source)

    def test_array_is_a_single_argument(self):
        for items in ([], ["one"], ["one", {"Ref": "AWS::Region"}]):
            with self.subTest(items=items):
                source = {
                    "Transform": "AWS::LanguageExtensions",
                    "Resources": {
                        "Settings": {
                            "Type": "AWS::SSM::Parameter",
                            "Properties": {
                                "Type": "String",
                                "Value": {"Fn::ToJsonString": items},
                            },
                        }
                    },
                }
                self.assertEqual(TemplateGenerator(source).to_dict(), source)
