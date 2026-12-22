import unittest

from troposphere import (
    Equals,
    ForEach,
    GetAtt,
    Length,
    Output,
    Parameter,
    Ref,
    Sub,
    Template,
    ToJsonString,
)
from troposphere.sns import Topic
from troposphere.sqs import Queue
from troposphere.ssm import Parameter as SSMParameter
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

    def test_to_json_string(self):
        t = Template()
        t.set_transform("AWS::LanguageExtensions")
        t.add_resource(
            SSMParameter(
                "Endpoints",
                Type="String",
                Value=ToJsonString(GetAtt("Broker", "OpenWireEndpoints")),
            )
        )
        self.assertEqual(
            t.to_dict()["Resources"]["Endpoints"]["Properties"]["Value"],
            {"Fn::ToJsonString": {"Fn::GetAtt": ["Broker", "OpenWireEndpoints"]}},
        )


class TestLength(unittest.TestCase):
    def test_import_operand_is_a_single_argument(self):
        for operand in ({"Ref": "Names"}, [], ["one"], ["one", {"Ref": "AWS::Region"}]):
            with self.subTest(operand=operand):
                source = {
                    "Transform": "AWS::LanguageExtensions",
                    "Parameters": {"Names": {"Type": "CommaDelimitedList"}},
                    "Resources": {
                        "Queue": {
                            "Type": "AWS::SQS::Queue",
                            "Properties": {"DelaySeconds": {"Fn::Length": operand}},
                        }
                    },
                }
                generated = TemplateGenerator(source)
                self.assertIsInstance(generated.resources["Queue"].DelaySeconds, Length)
                self.assertEqual(generated.to_dict(), source)


FOREACH_TEMPLATE = {
    "Transform": "AWS::LanguageExtensions",
    "Parameters": {
        "Names": {"Type": "CommaDelimitedList"},
        "Stages": {"Type": "CommaDelimitedList"},
    },
    "Conditions": {
        "Fn::ForEach::StageConditions": [
            "Stage",
            {"Ref": "Stages"},
            {"Is${Stage}": {"Fn::Equals": [{"Ref": "AWS::StackName"}, "${Stage}"]}},
        ]
    },
    "Resources": {
        "Fn::ForEach::Queues": [
            "Name",
            {"Ref": "Names"},
            {
                "Queue${Name}": {
                    "Type": "AWS::SQS::Queue",
                    "Properties": {"QueueName": {"Fn::Sub": "app-${Name}"}},
                },
                "Fn::ForEach::DeadLetters": [
                    "Stage",
                    {"Ref": "Stages"},
                    {
                        "Queue${Name}${Stage}Dlq": {
                            "Type": "AWS::SQS::Queue",
                            "Properties": {
                                "QueueName": {"Fn::Sub": "app-${Name}-${Stage}-dlq"}
                            },
                        }
                    },
                ],
            },
        ]
    },
    "Outputs": {
        "Fn::ForEach::QueueArns": [
            "Name",
            {"Ref": "Names"},
            {
                "Queue${Name}Arn": {
                    "Value": {"Fn::GetAtt": [{"Fn::Sub": "Queue${Name}"}, "Arn"]}
                }
            },
        ]
    },
}


class TestForEach(unittest.TestCase):
    def setUp(self):
        self.t = Template()
        self.t.set_transform("AWS::LanguageExtensions")

    def test_build(self):
        t = self.t
        names = t.add_parameter(Parameter("Names", Type="CommaDelimitedList"))
        stages = t.add_parameter(Parameter("Stages", Type="CommaDelimitedList"))

        with t.foreach("StageConditions", "Stage", stages.ref()) as loop:
            loop.add_condition("Is${Stage}", Equals(Ref("AWS::StackName"), "${Stage}"))

        with t.foreach("Queues", "Name", names.ref()) as loop:
            queue = loop.add_resource(
                Queue("Queue${Name}", QueueName=Sub("app-${Name}"))
            )
            with loop.foreach("DeadLetters", "Stage", stages.ref()) as dlq:
                dlq.add_resource(
                    Queue(
                        "Queue${Name}${Stage}Dlq",
                        QueueName=Sub("app-${Name}-${Stage}-dlq"),
                    )
                )

        with t.foreach("QueueArns", "Name", names.ref()) as loop:
            loop.add_output(Output("Queue${Name}Arn", Value=GetAtt(queue, "Arn")))

        self.assertEqual(t.to_dict(), FOREACH_TEMPLATE)

    def test_without_with_statement(self):
        loop = self.t.foreach("Topics", "Name", ["A", "B"])
        loop.add_resource(Queue("Queue${Name}"))
        self.assertIn("Fn::ForEach::Topics", self.t.to_dict()["Resources"])

    def test_import(self):
        generated = TemplateGenerator(FOREACH_TEMPLATE)
        self.assertEqual(generated.to_dict(), FOREACH_TEMPLATE)
        queues = generated.loops[1]
        self.assertIsInstance(queues, ForEach)
        self.assertIsInstance(queues.fragment["Queue${Name}"], Queue)
        self.assertIsInstance(queues.fragment["Fn::ForEach::DeadLetters"], ForEach)

    def test_alphanumeric_placeholder(self):
        with self.t.foreach("Queues", "Name", ["a-b", "c"]) as loop:
            loop.add_resource(Queue("Queue&{Name}"))
        self.assertIn("Queue&{Name}", self.t.loops[0].fragment)

    def test_references_wrap_placeholder_title_in_sub(self):
        with self.t.foreach("Queues", "Name", ["A"]) as loop:
            queue = loop.add_resource(Queue("Queue${Name}"))
        sub = {"Fn::Sub": "Queue${Name}"}
        self.assertEqual(Ref(queue).to_dict(), {"Ref": sub})
        self.assertEqual(GetAtt(queue, "Arn").to_dict(), {"Fn::GetAtt": [sub, "Arn"]})

    def test_depends_on_looped_resource_not_supported(self):
        with self.t.foreach("Queues", "Name", ["A"]) as loop:
            queue = loop.add_resource(Queue("Queue${Name}"))
            with self.assertRaises(ValueError):
                Topic("Topic${Name}", DependsOn=queue)
            with self.assertRaises(ValueError):
                Topic("Topic${Name}", DependsOn=[queue])

    def test_alphanumeric_placeholder_title_cannot_be_referenced(self):
        with self.t.foreach("Queues", "Name", ["a-b"]) as loop:
            queue = loop.add_resource(Queue("Queue&{Name}"))
        with self.assertRaises(ValueError):
            Ref(queue)

    def test_placeholder_outside_loop(self):
        t = self.t
        with self.assertRaises(ValueError):
            t.add_resource(Queue("Queue${Name}"))
        with self.assertRaises(ValueError):
            Queue("Queue${Name}", template=t)
        with self.assertRaises(ValueError):
            t.add_output(Output("Queue${Name}Arn", Value="arn"))
        with self.assertRaises(ValueError):
            t.add_condition("Is${Stage}", Equals("a", "b"))

    def test_titles_still_validated(self):
        for title in ("Queue-1", "Queue${Name", "Queue${}", "Queue#{Name}"):
            with self.subTest(title=title):
                with self.assertRaises(ValueError):
                    Queue(title)
        with self.assertRaises(ValueError):
            Parameter("Name${Name}", Type="String")

    def test_entry_must_use_loop_identifier(self):
        loop = self.t.foreach("Queues", "Name", ["A"])
        with self.assertRaises(ValueError):
            loop.add_resource(Queue("Queue"))
        with self.assertRaises(ValueError):
            loop.add_resource(Queue("Queue${Name}${Stage}"))
        nested = loop.foreach("DeadLetters", "Stage", ["dev"])
        with self.assertRaises(ValueError):
            nested.add_resource(Queue("Queue${Name}"))

    def test_loop_holds_one_section(self):
        loop = self.t.foreach("Queues", "Name", ["A"])
        loop.add_resource(Queue("Queue${Name}"))
        with self.assertRaises(ValueError):
            loop.add_output(Output("Queue${Name}Arn", Value="arn"))
        nested = loop.foreach("DeadLetters", "Stage", ["dev"])
        with self.assertRaises(ValueError):
            nested.add_condition("Is${Stage}", Equals("a", "b"))

    def test_duplicate_entry(self):
        loop = self.t.foreach("Queues", "Name", ["A"])
        loop.add_resource(Queue("Queue${Name}"))
        with self.assertRaises(ValueError):
            loop.add_resource(Queue("Queue${Name}"))

    def test_loop_names_unique_across_template(self):
        t = self.t
        loop = t.foreach("Queues", "Name", ["A"])
        with self.assertRaises(ValueError):
            t.foreach("Queues", "Name", ["A"])
        with self.assertRaises(ValueError):
            loop.foreach("Queues", "Stage", ["dev"])
        with self.assertRaises(ValueError):
            t.add_resource(Queue("Queues"))
        t.add_resource(Queue("Topics"))
        with self.assertRaises(ValueError):
            t.foreach("Topics", "Name", ["A"])

    def test_invalid_loop_name_or_identifier(self):
        with self.assertRaises(ValueError):
            self.t.foreach("Queue-Loop", "Name", ["A"])
        with self.assertRaises(ValueError):
            self.t.foreach("Queues", "Queue Name", ["A"])

    def test_empty_loop(self):
        self.t.foreach("Queues", "Name", ["A"])
        with self.assertRaises(ValueError):
            self.t.to_dict()
