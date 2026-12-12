patches = [
    # Rename AWS::ECR::ReplicationConfiguration.ReplicationConfiguration to AWS::ECR::ReplicationConfiguration.ReplicationConfigurationProperty
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::ECR::ReplicationConfiguration.ReplicationConfiguration",
        "path": "/PropertyTypes/AWS::ECR::ReplicationConfiguration.ReplicationConfigurationProperty",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::ECR::ReplicationConfiguration/Properties/ReplicationConfiguration/Type",
        "value": "ReplicationConfigurationProperty",
    },
    # Spec 274.0.0 added PublicPremiumRepository with its own
    # RepositoryCatalogData, which collides with PublicRepository's. Keep the
    # existing type and rename the new one.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::ECR::PublicPremiumRepository.RepositoryCatalogData",
        "path": "/PropertyTypes/AWS::ECR::PublicPremiumRepository.PublicPremiumRepositoryCatalogData",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::ECR::PublicPremiumRepository/Properties/RepositoryCatalogData/Type",
        "value": "PublicPremiumRepositoryCatalogData",
    },
]
