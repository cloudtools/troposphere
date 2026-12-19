patches = [
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::BedrockAgentCore::GatewayTarget.SchemaDefinition/Properties/Items/Type",
        "value": "object",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::BedrockAgentCore::PolicyEngine.ApiKeyCredentialProvider",
        "path": "/PropertyTypes/AWS::BedrockAgentCore::PolicyEngine.PolicyEngineApiKeyCredentialProvider",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::BedrockAgentCore::PolicyEngine.PolicyInformationProviderCredentialProvider/Properties/ApiKey/Type",
        "value": "PolicyEngineApiKeyCredentialProvider",
    },
]
