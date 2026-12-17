"""Run once after configuring AWS credentials and AWS_REGION."""
import os, boto3
region=os.environ.get("AWS_REGION","ap-south-1")
name=os.environ.get("DYNAMODB_TABLE","StockerA")
ddb=boto3.resource("dynamodb",region_name=region)
try:
    table=ddb.create_table(
        TableName=name,
        KeySchema=[{"AttributeName":"PK","KeyType":"HASH"},{"AttributeName":"SK","KeyType":"RANGE"}],
        AttributeDefinitions=[{"AttributeName":"PK","AttributeType":"S"},{"AttributeName":"SK","AttributeType":"S"}],
        BillingMode="PAY_PER_REQUEST")
    table.wait_until_exists()
    print(f"Created DynamoDB table: {name}")
except ddb.meta.client.exceptions.ResourceInUseException:
    print(f"Table {name} already exists.")
