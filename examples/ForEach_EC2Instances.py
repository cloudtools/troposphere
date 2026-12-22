# Fn::ForEach example from
# https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/intrinsic-function-reference-foreach-example-outputs.html
#
# A Resources loop creates three instances, looking up each one's settings in
# a mapping with Ref to the loop identifier and a FindInMap default. Outputs
# outside the loop refer to an expanded instance by its final name.
from troposphere import FindInMap, GetAtt, Output, Ref, Template
from troposphere.ec2 import Instance

t = Template()
t.set_version("2010-09-09")
t.set_transform("AWS::LanguageExtensions")
t.add_mapping(
    "Instances",
    {
        "InstanceType": {"B": "m5.4xlarge", "C": "c5.2xlarge"},
        "ImageId": {"A": "ami-id1"},
    },
)

with t.foreach("Instances", "Identifier", ["A", "B", "C"]) as loop:
    identifier = Ref("Identifier")
    loop.add_resource(
        Instance(
            "Instance${Identifier}",
            InstanceType=FindInMap(
                "Instances", "InstanceType", identifier, "m5.xlarge"
            ),
            ImageId=FindInMap("Instances", "ImageId", identifier, "ami-id-default"),
        )
    )

t.add_output(
    Output(
        "SecondInstanceId",
        Description="Instance Id for InstanceB",
        Value=Ref("InstanceB"),
    )
)
t.add_output(
    Output(
        "SecondPrivateIp",
        Description="Private IP for InstanceB",
        Value=GetAtt("InstanceB", "PrivateIp"),
    )
)

print(t.to_json())
