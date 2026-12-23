import unittest

from troposphere import Ref
from troposphere.events import Rule


class TestRuleScheduleExpression(unittest.TestCase):
    def test_valid(self):
        for expr in (
            "rate(1 minute)",
            "rate(5 minutes)",
            "rate(1 hour)",
            "rate(12 hours)",
            "rate(1 day)",
            "rate(7 days)",
            "cron(0 12 * * ? *)",
            "cron(0/15 * * * ? *)",
        ):
            Rule("R", ScheduleExpression=expr).to_dict()

    def test_helper_function_is_not_validated(self):
        Rule("R", ScheduleExpression=Ref("Param")).to_dict()

    def test_invalid(self):
        for expr in (
            "rate(1 minutes)",
            "rate(5 minute)",
            "rate(0 minutes)",
            "rate(5 weeks)",
            "rate(five minutes)",
            "cron(0 12 * * ?)",
            "cron(0 12 * * ? * *)",
            "every 5 minutes",
            "",
        ):
            with self.assertRaises(ValueError, msg=expr):
                Rule("R", ScheduleExpression=expr)

    def test_non_string(self):
        with self.assertRaises(TypeError):
            Rule("R", ScheduleExpression=5)
