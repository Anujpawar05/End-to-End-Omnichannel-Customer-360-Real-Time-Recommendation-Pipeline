output "s3_bucket_name" {
  description = "Customer360 S3 bucket name"
  value       = aws_s3_bucket.customer360.id
}

output "s3_bucket_arn" {
  description = "Customer360 S3 bucket ARN"
  value       = aws_s3_bucket.customer360.arn
}
output "snowflake_role_arn" {
  description = "IAM role ARN for Snowflake storage integration"
  value       = aws_iam_role.snowflake.arn
}