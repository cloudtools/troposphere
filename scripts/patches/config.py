patches = [
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::Config::ConfigRule.SourceDetail",
        "path": "/PropertyTypes/AWS::Config::ConfigRule.SourceDetails",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::Config::ConfigRule.Source/Properties/SourceDetails/ItemType",
        "value": "SourceDetails",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::Config::ConfigurationAggregator.AccountAggregationSource",
        "path": "/PropertyTypes/AWS::Config::ConfigurationAggregator.AccountAggregationSources",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::Config::ConfigurationAggregator/Properties/AccountAggregationSources/ItemType",
        "value": "AccountAggregationSources",
    },
    # Spec 273.0.0 added ConformancePack Scope and Source property types,
    # which collide with ConfigRule.Scope and ConfigRule.Source. Keep the
    # ConfigRule types backward compatible and rename the new ones.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::Config::ConformancePack.Scope",
        "path": "/PropertyTypes/AWS::Config::ConformancePack.ConformancePackScope",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::Config::ConformancePack/Properties/Scope/Type",
        "value": "ConformancePackScope",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::Config::ConformancePack.Source",
        "path": "/PropertyTypes/AWS::Config::ConformancePack.ConformancePackSource",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::Config::ConformancePack/Properties/Source/Type",
        "value": "ConformancePackSource",
    },
]
