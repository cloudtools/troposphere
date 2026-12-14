import copy

import pytest

from troposphere import Template
from troposphere.s3 import Bucket
from troposphere.template_generator import (
    ResourceTypeNotDefined,
    ResourceTypeNotFound,
    TemplateGenerator,
)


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
