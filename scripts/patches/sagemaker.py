patches = [
    # Rename AWS::SageMaker::Device.Device to AWS::SageMaker::Device.DeviceProperty
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::Device.Device",
        "path": "/PropertyTypes/AWS::SageMaker::Device.DeviceProperty",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::SageMaker::Device/Properties/Device/Type",
        "value": "DeviceProperty",
    },
    # Rename AWS::SageMaker::ModelBiasJobDefinition.EndpointInput to AWS::SageMaker::ModelBiasJobDefinition.ModelBiasEndpointInput
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::ModelBiasJobDefinition.EndpointInput",
        "path": "/PropertyTypes/AWS::SageMaker::ModelBiasJobDefinition.ModelBiasEndpointInput",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::ModelBiasJobDefinition.ModelBiasJobInput/Properties/EndpointInput/Type",
        "value": "ModelBiasEndpointInput",
    },
    # Rename AWS::SageMaker::ModelExplainabilityJobDefinition.EndpointInput to AWS::SageMaker::ModelExplainabilityJobDefinition.ModelExplainabilityEndpointInput
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::ModelExplainabilityJobDefinition.EndpointInput",
        "path": "/PropertyTypes/AWS::SageMaker::ModelExplainabilityJobDefinition.ModelExplainabilityEndpointInput",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::ModelExplainabilityJobDefinition.ModelExplainabilityJobInput/Properties/EndpointInput/Type",
        "value": "ModelExplainabilityEndpointInput",
    },
    # Rename AWS::SageMaker::ModelQualityJobDefinition.EndpointInput to AWS::SageMaker::ModelQualityJobDefinition.ModelQualityEndpointInput
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::ModelQualityJobDefinition.EndpointInput",
        "path": "/PropertyTypes/AWS::SageMaker::ModelQualityJobDefinition.ModelQualityEndpointInput",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::ModelQualityJobDefinition.ModelQualityJobInput/Properties/EndpointInput/Type",
        "value": "ModelQualityEndpointInput",
    },
    {
        "op": "remove",
        "path": "/PropertyTypes/AWS::SageMaker::ModelPackage.ModelPackageContainerDefinition/Properties/Environment/Type",
    },
    {
        "op": "add",
        "path": "/PropertyTypes/AWS::SageMaker::ModelPackage.ModelPackageContainerDefinition/Properties/Environment/PrimitiveType",
        "value": "Json",
    },
    {
        "op": "add",
        "path": "/PropertyTypes/AWS::SageMaker::ModelPackage.TransformJobDefinition/Properties/Environment/PrimitiveType",
        "value": "Json",
    },
    # Spec 273.0.0 added InferenceRouter with its own AsyncInference* property
    # types, which collide with the EndpointConfig ones. Keep the EndpointConfig
    # types backward compatible and rename the InferenceRouter ones (including
    # the AsyncInferenceConfig wrapper, whose references now differ).
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::InferenceRouter.AsyncInferenceConfig",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceConfig",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.RoutingTarget/Properties/AsyncInferenceConfig/Type",
        "value": "InferenceRouterAsyncInferenceConfig",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::InferenceRouter.AsyncInferenceClientConfig",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceClientConfig",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceConfig/Properties/ClientConfig/Type",
        "value": "InferenceRouterAsyncInferenceClientConfig",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::InferenceRouter.AsyncInferenceOutputConfig",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceOutputConfig",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceConfig/Properties/OutputConfig/Type",
        "value": "InferenceRouterAsyncInferenceOutputConfig",
    },
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::SageMaker::InferenceRouter.AsyncInferenceNotificationConfig",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceNotificationConfig",
    },
    {
        "op": "replace",
        "path": "/PropertyTypes/AWS::SageMaker::InferenceRouter.InferenceRouterAsyncInferenceOutputConfig/Properties/NotificationConfig/Type",
        "value": "InferenceRouterAsyncInferenceNotificationConfig",
    },
]
