# Creates one Ubuntu server on AWS with Docker installed.
# Run:  terraform init   then   terraform apply   (and terraform destroy when finished)

terraform {
  required_providers {
    aws = {
      source = "hashicorp/aws"
    }
  }
}

provider "aws" {
  region = "ap-south-1"   # Mumbai
}

variable "key_name" {
  description = "Name of an existing EC2 key pair (for SSH)"
  type        = string
}

variable "my_ip" {
  description = "Your public IP with /32, for example 49.37.10.20/32 (SSH is allowed only from here)"
  type        = string
}

# latest Ubuntu 22.04 image
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]   # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }
}

# firewall
resource "aws_security_group" "web" {
  name        = "incident-helper-sg"
  description = "HTTP for everyone, SSH only from my IP"

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.my_ip]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# the server
resource "aws_instance" "server" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = "t3.micro"
  key_name               = var.key_name
  vpc_security_group_ids = [aws_security_group.web.id]

  # runs once when the server first starts
  user_data = <<-EOF
    #!/bin/bash
    curl -fsSL https://get.docker.com | sh
    usermod -aG docker ubuntu
  EOF

  tags = {
    Name = "incident-helper"
  }
}

output "server_ip" {
  value = aws_instance.server.public_ip
}
