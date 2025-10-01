# Enterprise CI/CD Template Repository

A comprehensive, production-ready CI/CD template repository with enterprise-grade features, security scanning, and multi-language application examples.

## 🏗️ Architecture Overview

This repository provides a complete CI/CD pipeline template with:

- **Multi-stage security scanning** (Trivy, Snyk, Semgrep)
- **Infrastructure cost monitoring** (Infracost)
- **Blue-green deployments** with approval workflows
- **Self-hosted runner infrastructure**
- **Comprehensive monitoring and observability**
- **Example applications** in Node.js, Python, and Java

## 📁 Repository Structure

```
enterprise-cicd-template/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                    # Comprehensive CI pipeline
│   │   ├── cd-dev.yml                # Development deployment
│   │   ├── cd-prod.yml               # Production deployment (blue-green)
│   │   └── cost-check.yml            # Infrastructure cost analysis
│   └── ISSUE_TEMPLATE/               # Issue templates
├── docker/
│   ├── Dockerfile.multi-stage        # Multi-stage production Dockerfile
│   ├── docker-compose.yml            # Development and production compose
│   └── security-scan.sh              # Container security scanning script
├── examples/
│   ├── nodejs-app/                   # Enterprise Node.js application
│   ├── python-app/                   # Enterprise Python FastAPI application
│   └── java-springboot-app/          # Enterprise Java Spring Boot application
├── infrastructure/
│   ├── terraform/                    # Self-hosted runner infrastructure
│   └── monitoring/                   # Monitoring stack configuration
└── docs/                             # Documentation
```

## 🚀 Quick Start

### 1. Use This Template

Click "Use this template" button or:

```bash
gh repo create your-org/your-project --template uros75/enterprise-cicd-template
cd your-project
```

### 2. Configure Repository Secrets

Set up the following secrets in your GitHub repository:

#### Required Secrets
```bash
# Docker Registry
DOCKER_USERNAME=your-docker-username
DOCKER_PASSWORD=your-docker-password
DOCKER_REGISTRY=docker.io  # or your private registry

# Cloud Provider (choose one)
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_REGION=us-east-1

# Security Scanning
SNYK_TOKEN=your-snyk-token
CODECOV_TOKEN=your-codecov-token

# Slack Notifications (optional)
SLACK_WEBHOOK_URL=your-slack-webhook-url
```

#### Optional Secrets
```bash
# SonarQube (if using)
SONAR_TOKEN=your-sonar-token
SONAR_HOST_URL=https://sonarcloud.io

# Additional security tools
SEMGREP_APP_TOKEN=your-semgrep-token
```

### 3. Customize for Your Application

1. **Choose your application language**:
   - Copy the relevant example app (`nodejs-app`, `python-app`, or `java-springboot-app`)
   - Modify the application code for your needs

2. **Update workflow configurations**:
   - Edit `.github/workflows/ci.yml` to match your build process
   - Adjust deployment workflows for your infrastructure

3. **Configure infrastructure**:
   - Update Terraform configurations in `infrastructure/terraform/`
   - Modify monitoring configurations as needed

## 🔧 Features

### CI/CD Pipeline Features

#### Comprehensive CI (`ci.yml`)
- **Multi-language support** (Node.js, Python, Java)
- **Dependency vulnerability scanning** (Snyk, npm audit, safety)
- **Static code analysis** (SonarQube, Semgrep, ESLint, Bandit)
- **Container security scanning** (Trivy)
- **Test execution** with coverage reporting
- **Performance testing** (basic load testing)
- **Build artifact generation** and caching

#### Development Deployment (`cd-dev.yml`)
- **Automated deployment** to development environment
- **Canary deployment strategy** (10% traffic initially)
- **Automatic rollback** on health check failures
- **Integration testing** in deployed environment

#### Production Deployment (`cd-prod.yml`)
- **Blue-green deployment** strategy
- **Manual approval gates** for production releases
- **Comprehensive health checks** and smoke tests
- **Automatic rollback** capabilities
- **Deployment notifications** (Slack, email)

#### Cost Monitoring (`cost-check.yml`)
- **Infrastructure cost analysis** with Infracost
- **Cost trend tracking** and reporting
- **Budget alerts** and recommendations
- **Resource optimization suggestions**

### Security Features

#### Multi-Layer Security Scanning
- **Container vulnerability scanning** (Trivy)
- **Dependency vulnerability scanning** (Snyk, npm audit, safety)
- **Static application security testing** (Semgrep, Bandit)
- **Infrastructure security scanning** (Checkov, tfsec)
- **Secrets detection** (GitLeaks, TruffleHog)

#### Security Policies
- **Branch protection rules**
- **Required security checks** before deployment
- **Automated security updates** (Dependabot)
- **Security incident response** workflows

### Application Examples

#### Node.js Application
- **Express.js** with enterprise middleware
- **JWT authentication** and authorization
- **Rate limiting** and security headers
- **Comprehensive logging** with Winston
- **Health check endpoints**
- **API documentation** with Swagger

#### Python Application
- **FastAPI** with async support
- **SQLAlchemy** with async database operations
- **Redis caching** and session management
- **Structured logging** with structlog
- **Prometheus metrics** integration
- **Comprehensive error handling**

#### Java Spring Boot Application
- **Spring Security** with JWT
- **JPA/Hibernate** database integration
- **Redis caching** support
- **Actuator** health checks and metrics
- **OpenAPI 3** documentation
- **Comprehensive testing** setup

### Infrastructure Components

#### Docker Configuration
- **Multi-stage builds** for optimized images
- **Security-hardened** base images
- **Non-root user** execution
- **Health check** implementations
- **Development and production** configurations

#### Monitoring Stack
- **Prometheus** for metrics collection
- **Grafana** for visualization
- **Jaeger** for distributed tracing
- **Alertmanager** for alerting
- **Log aggregation** with Loki/ELK

## 🔐 Security Best Practices

### Container Security
- **Distroless or minimal base images**
- **Multi-stage builds** to reduce attack surface
- **Non-root user execution**
- **Read-only root filesystem**
- **Security scanning** in CI/CD pipeline

### Application Security
- **Input validation** and sanitization
- **Authentication and authorization**
- **Secure communication** (HTTPS/TLS)
- **Security headers** implementation
- **Secrets management** best practices

### Infrastructure Security
- **Infrastructure as Code** (IaC) security scanning
- **Network segmentation**
- **Access control** and least privilege
- **Security monitoring** and alerting
- **Regular security updates**

## 📊 Monitoring and Observability

### Metrics Collection
- **Application metrics** (response time, error rate, throughput)
- **Business metrics** (user registrations, transactions)
- **Infrastructure metrics** (CPU, memory, disk, network)
- **Custom metrics** for specific use cases

### Logging Strategy
- **Structured logging** with JSON format
- **Correlation IDs** for request tracing
- **Log aggregation** and centralization
- **Log retention** policies
- **Security event logging**

### Alerting
- **Multi-level alerting** (warning, critical)
- **Smart alerting** to reduce noise
- **Escalation policies**
- **Multiple notification channels**
- **Alert runbooks** and documentation

## 🧪 Testing Strategy

### Test Types
- **Unit tests** with high coverage (>80%)
- **Integration tests** for API endpoints
- **Contract tests** for API compatibility
- **End-to-end tests** for critical user journeys
- **Performance tests** for load validation
- **Security tests** for vulnerability assessment

### Test Automation
- **Automated test execution** in CI/CD
- **Parallel test execution** for speed
- **Test result reporting** and trends
- **Flaky test detection** and management
- **Test data management**

## 🚀 Deployment Strategies

### Blue-Green Deployment
- **Zero-downtime deployments**
- **Instant rollback** capability
- **Production validation** before traffic switch
- **Automated health checks**
- **Traffic monitoring** during switch

### Canary Deployment
- **Gradual traffic shifting** (10%, 25%, 50%, 100%)
- **Real-time monitoring** during rollout
- **Automatic rollback** on anomalies
- **A/B testing** capabilities
- **Feature flag** integration

## 🛠️ Customization Guide

### Adapting for Your Project

1. **Application Customization**:
   ```bash
   # Copy and modify example application
   cp -r examples/nodejs-app/ ./
   # Update package.json, Dockerfile, etc.
   ```

2. **Workflow Customization**:
   ```yaml
   # .github/workflows/ci.yml
   env:
     NODE_VERSION: '18'  # Update to your version
     REGISTRY: your-registry.com  # Your container registry
   ```

3. **Infrastructure Customization**:
   ```hcl
   # infrastructure/terraform/variables.tf
   variable "environment" {
     description = "Environment name"
     default     = "your-env"
   }
   ```

### Adding New Languages

1. **Create application example**:
   ```bash
   mkdir examples/your-language-app
   # Add application code and Dockerfile
   ```

2. **Update CI workflow**:
   ```yaml
   # Add new job for your language
   your-language-build:
     runs-on: ubuntu-latest
     steps:
       # Add build steps for your language
   ```

### Custom Security Scanning

1. **Add new security tools**:
   ```yaml
   # .github/workflows/ci.yml
   - name: Custom Security Scan
     run: |
       your-security-tool --scan .
   ```

2. **Configure tool-specific secrets**:
   ```bash
   # Add to repository secrets
   YOUR_TOOL_API_KEY=your-api-key
   ```

## 📚 Documentation

### Available Documentation
- **[Getting Started Guide](docs/getting-started.md)** - Quick setup instructions
- **[Security Guide](docs/security.md)** - Security best practices
- **[Deployment Guide](docs/deployment.md)** - Deployment strategies
- **[Monitoring Guide](docs/monitoring.md)** - Observability setup
- **[Troubleshooting Guide](docs/troubleshooting.md)** - Common issues and solutions

### API Documentation
- **Node.js API**: Available at `/api/docs` (Swagger UI)
- **Python API**: Available at `/api/docs` (ReDoc)
- **Java API**: Available at `/swagger-ui.html` (Swagger UI)

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Setup
```bash
# Clone the repository
git clone https://github.com/uros75/enterprise-cicd-template.git
cd enterprise-cicd-template

# Set up development environment
make setup

# Run tests
make test

# Run security checks
make security-check
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

### Getting Help
- **Issues**: [GitHub Issues](https://github.com/uros75/enterprise-cicd-template/issues)
- **Discussions**: [GitHub Discussions](https://github.com/uros75/enterprise-cicd-template/discussions)
- **Documentation**: [Wiki](https://github.com/uros75/enterprise-cicd-template/wiki)

### Community
- **Slack**: [Join our Slack](https://join.slack.com/enterprise-cicd)
- **Discord**: [Join our Discord](https://discord.gg/enterprise-cicd)

## 🎯 Roadmap

### Current Features
- ✅ Multi-language CI/CD pipelines
- ✅ Security scanning integration
- ✅ Blue-green deployments
- ✅ Infrastructure cost monitoring
- ✅ Comprehensive monitoring

### Upcoming Features
- 🔄 GitOps integration (ArgoCD)
- 🔄 Multi-cloud support (AWS, Azure, GCP)
- 🔄 Advanced testing strategies
- 🔄 Machine learning integration
- 🔄 Advanced security features

### Future Enhancements
- 📋 Service mesh integration
- 📋 Chaos engineering tools
- 📋 Advanced cost optimization
- 📋 Multi-region deployments
- 📋 Compliance automation

## 📈 Metrics and Analytics

### CI/CD Metrics
- **Build success rate**: >95%
- **Deployment frequency**: Multiple times per day
- **Lead time**: <30 minutes
- **Recovery time**: <15 minutes
- **Security scan coverage**: 100%

### Quality Gates
- **Code coverage**: >80%
- **Security vulnerabilities**: 0 high/critical
- **Performance degradation**: <5%
- **Infrastructure costs**: Within budget
- **Documentation coverage**: >90%

---

## ⭐ Star this repository if you find it useful!

For more enterprise DevOps solutions, check out our [DevOps Collection](https://github.com/uros75/devops-collection).
