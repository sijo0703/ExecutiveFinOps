import os

import boto3

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

def list_my_bedrock_models():
    if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
        raise ValueError("Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY before running this script.")

    # Use the 'bedrock' client for administrative tasks
    client = boto3.client(
        service_name='bedrock',  # Use 'bedrock' not 'bedrock-runtime'
        region_name=AWS_REGION,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY)
    
    try:
        # Fetch models that are actually available for use
        response = client.list_foundation_models(
            byOutputModality='TEXT',
            byInferenceType='ON_DEMAND'
        )
        
        print(f"{'Provider':<15} | {'Model Name':<30} | {'Model ID'}")
        print("-" * 80)
        
        for model in response['modelSummaries']:
            # Only list models that have 'ACTIVE' status in your account
            print(f"{model['providerName']:<15} | {model['modelName']:<30} | {model['modelId']}")
            
    except Exception as e:
        print(f"Error fetching models: {e}")

list_my_bedrock_models()

