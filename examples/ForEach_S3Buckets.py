# Fn::ForEach example "Reference replicated AWS::S3::Bucket resources" from
# https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/intrinsic-function-reference-foreach-example-outputs.html
#
# A Resources loop creates three buckets, and an Outputs loop with a nested
# loop emits the Arn, DomainName and WebsiteURL of each one.
from troposphere import GetAtt, Output, Ref, Sub, Template
from troposphere.s3 import (
    Bucket,
    MetricsConfiguration,
    RedirectRule,
    RoutingRule,
    RoutingRuleCondition,
    WebsiteConfiguration,
)

t = Template()
t.set_version("2010-09-09")
t.set_transform("AWS::LanguageExtensions")

with t.foreach("Buckets", "Identifier", ["A", "B", "C"]) as loop:
    bucket = loop.add_resource(
        Bucket(
            "S3Bucket${Identifier}",
            AccessControl="PublicRead",
            MetricsConfigurations=[
                MetricsConfiguration(Id=Sub("EntireBucket${Identifier}"))
            ],
            WebsiteConfiguration=WebsiteConfiguration(
                IndexDocument="index.html",
                ErrorDocument="error.html",
                RoutingRules=[
                    RoutingRule(
                        RoutingRuleCondition=RoutingRuleCondition(
                            HttpErrorCodeReturnedEquals="404",
                            KeyPrefixEquals="out1/",
                        ),
                        RedirectRule=RedirectRule(
                            HostName="ec2-11-22-333-44.compute-1.amazonaws.com",
                            ReplaceKeyPrefixWith="report-404/",
                        ),
                    )
                ],
            ),
            DeletionPolicy="Retain",
            UpdateReplacePolicy="Retain",
        )
    )

# Loop names must be unique across the template, so the outputs need their own
# loop. GetAtt on a looped bucket refers to it with Fn::Sub.
with t.foreach("BucketOutputs", "Identifier", ["A", "B", "C"]) as loop:
    with loop.foreach(
        "GetAttLoop", "Property", ["Arn", "DomainName", "WebsiteURL"]
    ) as attributes:
        attributes.add_output(
            Output(
                "S3Bucket${Identifier}${Property}",
                Value=GetAtt(bucket, Ref("Property")),
            )
        )

print(t.to_json())
