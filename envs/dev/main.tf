terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.0"
    }
  }
}

provider "aws" {
  region = "eu-central-1"
}

locals {
  prefix      = var.prefix
  alert_email = var.alert_email
}

module "database" {
  source     = "../../modules/dynamodb"
  table_name = "${local.prefix}-table"
}

module "sns_alerts" {
  source     = "../../modules/sns"
  topic_name = "${local.prefix}-alerts"
  email      = local.alert_email
}

module "backend" {
  source              = "../../modules/lambda"
  function_name       = "${local.prefix}-lambda"
  dynamodb_table_name = module.database.table_name
  dynamodb_table_arn  = module.database.table_arn
  sns_topic_arn       = module.sns_alerts.topic_arn
  source_file         = "${path.module}/../../src/app.py"
}

module "api" {
  source               = "../../modules/api_gateway"
  api_name             = "${local.prefix}-api"
  lambda_invoke_arn    = module.backend.lambda_invoke_arn
  lambda_function_name = module.backend.function_name
}
