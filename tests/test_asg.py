import unittest

from troposphere import If, Ref, Select, Split
from troposphere.autoscaling import AutoScalingGroup
from troposphere.policies import AutoScalingRollingUpdate, UpdatePolicy


class TestAutoScalingGroup(unittest.TestCase):
    def test_exclusive(self):
        group = AutoScalingGroup(
            "mygroup",
            InstanceId="i-1234",
            LaunchConfigurationName="I'm a test",
            MaxSize="1",
            MinSize="1",
        )
        with self.assertRaises(ValueError):
            group.validate()

    def test_none(self):
        group = AutoScalingGroup(
            "mygroup",
            MaxSize="1",
            MinSize="1",
        )
        with self.assertRaises(ValueError):
            group.validate()

    def test_instanceid(self):
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            InstanceId="i-1234",
            MaxSize="1",
            MinSize="1",
        )
        self.assertIsNone(group.validate())

    def test_launchconfigurationname(self):
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            LaunchConfigurationName="I'm a test",
            MaxSize="1",
            MinSize="1",
        )
        self.assertIsNone(group.validate())

    def test_size_if(self):
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            LaunchConfigurationName="I'm a test",
            MaxSize=If("isstage", "1", "5"),
            MinSize="1",
            UpdatePolicy=UpdatePolicy(
                AutoScalingRollingUpdate=AutoScalingRollingUpdate(
                    PauseTime="PT5M",
                    MinInstancesInService="1",
                    MaxBatchSize="1",
                    WaitOnResourceSignals=True,
                )
            ),
        )
        self.assertIsNone(group.validate())

    def test_helperfn_as_updatepolicy(self):
        update_policy = UpdatePolicy(
            AutoScalingRollingUpdate=AutoScalingRollingUpdate(
                PauseTime="PT5M",
                MinInstancesInService="1",
                MaxBatchSize="1",
                WaitOnResourceSignals=True,
            )
        )
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            LaunchConfigurationName="I'm a test",
            MaxSize=If("isstage", "1", "5"),
            MinSize="1",
            UpdatePolicy=If("UseUpdatePolicy", update_policy, Ref("AWS::NoValue")),
        )
        self.assertIsNone(group.validate())

    def test_helperfn_as_AutoScalingRollingUpdate(self):
        update_policy = UpdatePolicy(
            AutoScalingRollingUpdate=If(
                "RollingUpdate",
                AutoScalingRollingUpdate(
                    PauseTime="PT5M",
                    MinInstancesInService="1",
                    MaxBatchSize="1",
                    WaitOnResourceSignals=True,
                ),
                Ref("AWS::NoValue"),
            ),
        )
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            LaunchConfigurationName="I'm a test",
            MaxSize=If("isstage", "1", "5"),
            MinSize="1",
            UpdatePolicy=If("UseUpdatePolicy", update_policy, Ref("AWS::NoValue")),
        )
        self.assertIsNone(group.validate())

    def test_AutoScalingRollingUpdate_all_defaults(self):
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            LaunchConfigurationName="I'm a test",
            MaxSize="1",
            MinSize="1",
            UpdatePolicy=UpdatePolicy(
                AutoScalingRollingUpdate=AutoScalingRollingUpdate()
            ),
        )
        self.assertIsNone(group.validate())

    def rolling_update_group(self, maximum, minimum):
        return AutoScalingGroup(
            "Servers",
            AvailabilityZones=["eu-west-1a"],
            LaunchConfigurationName="Example",
            MinSize="1",
            MaxSize=maximum,
            UpdatePolicy=UpdatePolicy(
                AutoScalingRollingUpdate=AutoScalingRollingUpdate(
                    MinInstancesInService=minimum
                )
            ),
        )

    def test_select_as_max_size(self):
        maximum = Select(2, Split("|", Ref("Scaling")))
        resource = self.rolling_update_group(maximum, 1).to_dict()
        self.assertEqual(resource["Properties"]["MaxSize"], maximum.to_dict())

    def test_select_as_min_instances_in_service(self):
        minimum = Select(0, Split("|", Ref("Scaling")))
        resource = self.rolling_update_group("4", minimum).to_dict()
        rolling = resource["UpdatePolicy"]["AutoScalingRollingUpdate"]
        self.assertEqual(rolling["MinInstancesInService"], minimum.to_dict())

    def test_AutoScalingRollingUpdate_validation(self):
        update_policy = UpdatePolicy(
            AutoScalingRollingUpdate=AutoScalingRollingUpdate(
                MinInstancesInService="2", MaxBatchSize="1"
            )
        )
        group = AutoScalingGroup(
            "mygroup",
            AvailabilityZones=["eu-west-1a", "eu-west-1b"],
            LaunchConfigurationName="I'm a test",
            MaxSize="2",
            MinSize="1",
            UpdatePolicy=update_policy,
        )

        with self.assertRaises(ValueError):
            group.validate()


if __name__ == "__main__":
    unittest.main()
