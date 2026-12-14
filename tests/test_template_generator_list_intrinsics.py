import copy

import pytest

from troposphere.template_generator import TemplateGenerator

SUBNETS = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]


def load_balancer(subnets, **sections):
    return dict(
        sections,
        Resources={
            "Balancer": {
                "Type": "AWS::ElasticLoadBalancingV2::LoadBalancer",
                "Properties": {"Subnets": subnets},
            }
        },
    )


def list_property_cases():
    subnet_parameter = {"SubnetIds": {"Type": "CommaDelimitedList"}}
    condition = {"UseFirst": {"Fn::Equals": [{"Ref": "Stage"}, "prod"]}}
    return [
        (
            "list-parameter-ref",
            load_balancer({"Ref": "SubnetIds"}, Parameters=subnet_parameter),
        ),
        (
            "conditional-list",
            load_balancer(
                {"Fn::If": ["UseFirst", SUBNETS, list(reversed(SUBNETS))]},
                Parameters={"Stage": {"Type": "String"}},
                Conditions=condition,
            ),
        ),
        (
            "mapped-list",
            load_balancer(
                {"Fn::FindInMap": ["Network", "prod", "Subnets"]},
                Mappings={"Network": {"prod": {"Subnets": SUBNETS}}},
            ),
        ),
        (
            "split-list",
            load_balancer(
                {"Fn::Split": [",", {"Ref": "SubnetCsv"}]},
                Parameters={"SubnetCsv": {"Type": "String"}},
            ),
        ),
        ("literal-list", load_balancer(SUBNETS)),
        (
            "scalar-refs-in-list",
            load_balancer(
                [{"Ref": "FirstSubnet"}, {"Ref": "SecondSubnet"}],
                Parameters={
                    "FirstSubnet": {"Type": "String"},
                    "SecondSubnet": {"Type": "String"},
                },
            ),
        ),
        (
            "conditional-list-item",
            load_balancer(
                [
                    {"Fn::If": ["UseFirst", SUBNETS[0], SUBNETS[1]]},
                    "subnet-0123456789abcdef2",
                ],
                Parameters={"Stage": {"Type": "String"}},
                Conditions=condition,
            ),
        ),
        (
            "nested-property-ref",
            {
                "Parameters": {"Methods": {"Type": "CommaDelimitedList"}},
                "Resources": {
                    "Bucket": {
                        "Type": "AWS::S3::Bucket",
                        "Properties": {
                            "CorsConfiguration": {
                                "CorsRules": [
                                    {
                                        "AllowedMethods": {"Ref": "Methods"},
                                        "AllowedOrigins": ["https://example.com"],
                                    }
                                ]
                            }
                        },
                    }
                },
            },
        ),
    ]


@pytest.mark.parametrize(
    "case,template",
    list_property_cases(),
    ids=lambda x: x if isinstance(x, str) else None,
)
def test_list_property_roundtrip(case, template):
    original = copy.deepcopy(template)
    generated = TemplateGenerator(template)
    assert generated.to_dict() == original
    assert template == original


def test_non_intrinsic_mapping_is_still_rejected():
    with pytest.raises(TypeError):
        TemplateGenerator(load_balancer({"NotAnIntrinsic": SUBNETS}))
