resource "aws_iam_policy" "snowflake_read" {
  name        = "customer360-snowflake-read"
  description = "Read-only access to Customer360 raw data"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "s3:GetBucketLocation"
        Resource = aws_s3_bucket.customer360.arn
      },
      {
        Effect   = "Allow"
        Action   = "s3:ListBucket"
        Resource = aws_s3_bucket.customer360.arn
        Condition = {
          StringLike = {
            "s3:prefix" = ["raw/", "raw/*"]
          }
        }
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]
        Resource = "${aws_s3_bucket.customer360.arn}/raw/*"
      }
    ]
  })
}
resource "aws_iam_role" "snowflake" {
  name = "customer360-snowflake"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Deny"
      Principal = "*"
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "snowflake_read" {
  role       = aws_iam_role.snowflake.name
  policy_arn = aws_iam_policy.snowflake_read.arn
}