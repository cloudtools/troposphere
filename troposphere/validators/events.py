# Copyright (c) 2012-2026, Mark Peek <mark@peek.org>
# All rights reserved.
#
# See LICENSE file for full license.

import re


def validate_schedule_expression(x):
    """
    Property: Rule.ScheduleExpression
    """
    if not isinstance(x, str):
        raise TypeError(f"ScheduleExpression must be a string, got {x!r}")

    _RATE_RE = re.compile(r"^rate\((\d+) (minutes?|hours?|days?)\)$")
    _CRON_RE = re.compile(r"^cron\((\S+(?: \S+){5})\)$")

    rate = _RATE_RE.match(x)
    if rate:
        value, unit = int(rate.group(1)), rate.group(2)
        if value < 1:
            raise ValueError("ScheduleExpression rate value must be at least 1")
        if value == 1 and unit.endswith("s"):
            raise ValueError(
                "ScheduleExpression rate unit must be singular when the value is 1"
            )
        if value > 1 and not unit.endswith("s"):
            raise ValueError(
                "ScheduleExpression rate unit must be plural when the value is "
                "greater than 1"
            )
        return x

    if _CRON_RE.match(x):
        return x

    raise ValueError(
        "ScheduleExpression must be 'rate(<value> <unit>)' or "
        "'cron(<minutes> <hours> <day-of-month> <month> <day-of-week> <year>)', "
        "got %r" % x
    )
