data "aws_caller_identity" "current" {}

resource "aws_kms_key" "sre" {
  description             = "KMS key for sre-incident-agents"
  deletion_window_in_days = 30
  enable_key_rotation     = true
}

resource "aws_ecs_cluster" "sre" {
  name = "${var.project_name}-ecs"
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_s3_bucket" "audit_reports" {
  bucket = "${var.project_name}-audit-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_public_access_block" "audit_reports" {
  bucket                  = aws_s3_bucket.audit_reports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "audit_reports" {
  bucket = aws_s3_bucket.audit_reports.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.sre.arn
    }
  }
}

resource "aws_secretsmanager_secret" "runtime" {
  name       = "${var.project_name}/runtime"
  kms_key_id = aws_kms_key.sre.arn
}

resource "aws_budgets_budget" "sre_monthly" {
  name         = "${var.project_name}-usd-25"
  budget_type  = "COST"
  limit_amount = "25"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
}
