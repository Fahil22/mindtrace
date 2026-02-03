# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do NOT** create a public GitHub issue
2. Email the maintainers directly (add your email here)
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond within 48 hours and work with you to address the issue.

## Security Best Practices

When using MindTrace in production:

1. **Enable PII Masking** - Always mask sensitive data in traces
2. **Use HTTPS** - Deploy the server behind HTTPS
3. **Authentication** - Add authentication middleware (not included by default)
4. **Network Isolation** - Run the collector on internal networks only
5. **Data Retention** - Configure appropriate retention policies for trace data
