import os
import json
import boto3

dynamodb = boto3.client('dynamodb')
sns = boto3.client('sns')

TABLE_NAME = os.environ.get('TABLE_NAME')
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN')

def lambda_handler(event, context):
    try:
        # GET HTTP method check 
        # (Though we route via API Gateway POST, the route might allow ANY in our config)
        http_method = event.get('requestContext', {}).get('http', {}).get('method', 'POST')
        if http_method != 'POST':
            return {
                'statusCode': 405,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'message': 'Method Not Allowed'})
            }
            
        # Parse body
        body = event.get('body', '{}')
        if event.get('isBase64Encoded', False):
            import base64
            body = base64.b64decode(body).decode('utf-8')
            
        data = json.loads(body)
        
        metric_name = data.get('metric_name')
        value_str = data.get('value')
        
        if metric_name is None or value_str is None:
            return {
                'statusCode': 400,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'message': "Missing 'metric_name' or 'value' in request body"})
            }
            
        value = float(value_str)
        
        # Get threshold from DynamoDB
        response = dynamodb.get_item(
            TableName=TABLE_NAME,
            Key={'metric_name': {'S': metric_name}}
        )
        
        if 'Item' not in response:
            return {
                'statusCode': 404,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'message': f"Threshold for metric '{metric_name}' not found"})
            }
            
        threshold = float(response['Item']['threshold']['N'])
        
        alert_sent = False
        if value > threshold:
            alert_sent = True
            msg = f"[ALERT] Metric '{metric_name}' exceeded threshold! Value: {value}, Threshold: {threshold}"
            print(msg)
            
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=f"Alert: {metric_name} threshold exceeded",
                Message=msg
            )
        
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({
                'alert_sent': alert_sent,
                'metric_name': metric_name,
                'value': value,
                'threshold': threshold
            })
        }
        
    except json.JSONDecodeError:
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'message': 'Invalid JSON body'})
        }
    except ValueError:
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'message': 'Value must be a number'})
        }
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'message': 'Internal server configuration error'})
        }
