output "api_url" {
  value       = module.api.api_url
  description = "The URL of the API Gateway"
}

output "sns_topic_arn" {
  value       = module.sns_alerts.topic_arn
  description = "ARN of the SNS topic"
}

output "dynamodb_table_name" {
  value       = module.database.table_name
  description = "Name of the DynamoDB table"
}

output "lambda_function_name" {
  value       = module.backend.function_name
  description = "Name of the created Lambda function"
}
