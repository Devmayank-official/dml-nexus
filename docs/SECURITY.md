# Security Policy

**Last Updated:** March 7, 2026  
**Version:** 0.1.0

**Developed by:** [DML Labs](https://github.com/devmayank-official)  
**Contact:** devmayank.inbox@gmail.com

---

## Supported Versions

| Version | Supported | End of Support |
| ------- | --------- | -------------- |
| 0.1.x   | ✅ Yes    | Current        |

---

## Reporting a Vulnerability

**We take security seriously!**

If you discover a security vulnerability, please report it responsibly.

### **DO:**

- ✅ Email: security@dml-nexus.dev
- ✅ Include version affected
- ✅ Include steps to reproduce
- ✅ Include impact assessment
- ✅ Allow 48 hours for response

### **DON'T:**

- ❌ Report via public GitHub issues
- ❌ Exploit vulnerabilities
- ❌ Share with others before fix
- ❌ Demand payment/rewards

---

## Security Features

### **Enterprise Security Standards**

| Feature | Status | Description |
|---------|--------|-------------|
| **0% eval()** | ✅ Implemented | No dynamic code execution |
| **Input Sanitization** | ✅ OWASP | SSRF, path traversal protection |
| **Secret Storage** | ✅ Keyring | OS-level credential storage |
| **Encryption** | ✅ AES-256-GCM | Config encryption |
| **Audit Logging** | ✅ Tamper-evident | Checksum chaining |
| **Type Safety** | ✅ Pydantic v2 | Runtime validation |

---

## Security Best Practices

### **For Users**

1. **Protect API Keys**
   ```bash
   # Store securely
   dml-nexus config set ai.api_key $API_KEY --secret
   
   # Or use environment variables
   export DML_NEXUS_AI_GEMINI_API_KEY=$API_KEY
   ```

2. **Enable Audit Logging**
   ```bash
   dml-nexus config set audit_log_enabled true
   ```

3. **Review Workflow Conditions**
   ```yaml
   # Validate conditions before running
   dml-nexus workflow validate deployment.yaml
   ```

4. **Use Profiles for Separation**
   ```bash
   # Separate dev/staging/production
   dml-nexus profile create production --type production
   ```

5. **Regular Cleanup**
   ```bash
   dml-nexus system cleanup --logs --cache
   ```

---

## Known Security Limitations

### **Current Limitations**

1. **Local Storage Only**
   - Database not encrypted at rest
   - Workaround: Use OS-level encryption

2. **No RBAC (Role-Based Access Control)**
   - Single user assumed
   - Workaround: Use OS user permissions

3. **No Network Encryption**
   - API calls use HTTPS (provider responsibility)
   - Local communication unencrypted

### **Planned for v0.2.0**

- [ ] Database encryption at rest
- [ ] Multi-user support with RBAC
- [ ] Network traffic encryption for local server mode
- [ ] Security scanning in CI/CD

---

## Vulnerability Disclosure Process

```
1. Discovery
   └─ Researcher finds vulnerability

2. Report
   └─ Email security@dml-nexus.dev

3. Acknowledgment (48 hours)
   └─ We confirm receipt

4. Assessment (7 days)
   └─ We evaluate severity

5. Fix Development (varies)
   └─ We develop and test fix

6. Release (varies)
   └─ We publish patched version

7. Disclosure (after release)
   └─ Public announcement
```

---

## Security Testing

### **Automated Scans**

```bash
# Bandit security scan
bandit -r src/ -c pyproject.toml

# Safety check for dependencies
safety check

# Dependency review
pip review --security
```

### **Manual Review**

- Code review for all PRs
- Security-focused testing
- Penetration testing (planned)

---

## Incident Response

### **Critical Vulnerability**

1. **Immediate** - Acknowledge report
2. **24 hours** - Develop fix
3. **48 hours** - Release patch
4. **72 hours** - Public disclosure

### **High Severity**

1. **48 hours** - Acknowledge report
2. **7 days** - Develop fix
3. **14 days** - Release patch
4. **30 days** - Public disclosure

---

## Compliance

### **SOC2**

- ✅ Access controls
- ✅ Audit logging
- ✅ Encryption
- 🔄 Risk assessment (in progress)

Generate SOC2 report:
```bash
dml-nexus compliance report --format soc2
```

### **GDPR**

- ✅ Data minimization
- ✅ Purpose limitation
- ✅ Storage limitation
- ✅ Security measures
- ✅ Individual rights

Generate GDPR report:
```bash
dml-nexus compliance report --format gdpr
```

---

## Security Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [CWE/SANS Top 25](https://cwe.mitre.org/top25/)
- [Python Security Best Practices](https://docs.python.org/3/library/security.html)

---

## Acknowledgments

We thank security researchers who responsibly disclose vulnerabilities.

**Hall of Fame:**
- (To be populated with responsible disclosures)

---

## Contact

**Security Team:**
- **Email:** security@dml-nexus.dev
- **PGP Key:** (Available upon request)
- **Response Time:** 48 hours

---

*Last Updated: March 7, 2026*  
*Version: 0.1.0*
