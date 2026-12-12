patches = [
    # Spec 274.0.0 added StorageLens with its own EncryptionConfiguration,
    # which collides with TableBucket's. Keep the existing type and rename the new one.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::S3Tables::StorageLens.EncryptionConfiguration",
        "path": "/PropertyTypes/AWS::S3Tables::StorageLens.StorageLensEncryptionConfiguration",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::S3Tables::StorageLens.S3BucketDestination/Properties/Encryption/Type",
        "value": "StorageLensEncryptionConfiguration",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::S3Tables::StorageLens.StorageLensTableDestination/Properties/Encryption/Type",
        "value": "StorageLensEncryptionConfiguration",
    },
]
