# Privacy Policy

**Last Updated:** March 7, 2026  
**Version:** 0.1.0

**Developed by:** [DML Labs](https://github.com/devmayank-official)  
**Contact:** devmayank.inbox@gmail.com

---

## Overview

DML Nexus: High-Performance Workflow Orchestration Engine is designed with privacy in mind. This document explains what data is collected, how it's used, and your rights.

---

## Data Collection

### **Local Data**

DML Nexus stores the following data locally on your machine:

| Data Type | Location | Purpose |
|-----------|----------|---------|
| **Configuration** | `~/.dml-nexus/config.json` | Application settings |
| **Database** | `~/.dml-nexus/data/dml_nexus.db` | Tasks, workflows, profiles |
| **Logs** | `~/.dml-nexus/logs/dml_nexus.log` | Debugging and troubleshooting |
| **Cache** | System cache directory | Performance optimization |
| **Audit Logs** | `~/.dml-nexus/data/audit.db` | Compliance and security |

### **What We DON'T Collect**

- ❌ **No telemetry data** - We don't track your usage
- ❌ **No usage analytics** - No data sent to analytics services
- ❌ **No personal information** sent to external servers
- ❌ **No API keys or credentials** stored in logs
- ❌ **No data shared** with third parties
- ❌ **No tracking cookies** or identifiers

---

## Data Usage

Local data is used for:

1. **Application Configuration** - Your settings and preferences
2. **Task/Workflow Storage** - Your defined tasks and workflows
3. **Logging** - Debugging and troubleshooting
4. **Audit Trails** - Compliance and security (optional)
5. **Caching** - Performance optimization

---

## Third-Party Services

### **AI Providers (Optional)**

If you choose to use AI features:

- **Google Gemini** - API calls to Google servers
- **OpenRouter** - API calls to OpenRouter servers

**Your data:**
- Prompts are sent to the selected AI provider
- Responses are cached locally
- API keys are stored securely (encrypted or in keyring)

**We recommend:**
- Never send sensitive information to AI providers
- Review provider privacy policies
- Use mock provider for offline/testing

### **Telegram Notifications (Optional)**

If you enable Telegram notifications:

- Task/workflow details are sent to Telegram Bot API
- Bot token and chat ID stored securely
- Messages encrypted in transit (HTTPS)

---

## Data Retention

| Data Type | Retention | Deletion |
|-----------|-----------|----------|
| **Configuration** | Until deleted | Manual or `dml-nexus config reset` |
| **Tasks/Workflows** | Until deleted | Manual or `dml-nexus task/workflow remove` |
| **Logs** | Rotated automatically | `dml-nexus system cleanup --logs` |
| **Audit Logs** | 90 days (default) | `dml-nexus compliance export` then delete |
| **Cache** | 7 days TTL | `dml-nexus system cleanup --cache` |

---

## Your Rights

You have the right to:

1. **Access** - View all your data
   ```bash
   dml-nexus config show
   dml-nexus task list
   dml-nexus workflow list
   ```

2. **Export** - Export your data
   ```bash
   dml-nexus config export --format json
   dml-nexus compliance export --format json
   ```

3. **Delete** - Delete your data
   ```bash
   dml-nexus task remove <name>
   dml-nexus workflow remove <name>
   dml-nexus config reset
   ```

4. **Anonymize** - Remove personal information
   ```bash
   # Clear logs
   dml-nexus system cleanup --logs
   
   # Clear audit logs
   rm ~/.dml-nexus/data/audit.db
   ```

5. **Opt-Out** - Disable optional features
   ```bash
   # Disable notifications
   dml-nexus config set notifications.enabled false
   
   # Disable AI
   dml-nexus config set ai.provider mock
   ```

---

## GDPR Compliance

DML Nexus supports GDPR requirements:

### **Lawful Basis**
- **Consent** - You choose to install and use
- **Contract** - Necessary for application functionality

### **Data Minimization**
- Only essential data collected
- Optional features clearly marked

### **Purpose Limitation**
- Data used only for stated purposes
- No secondary uses

### **Storage Limitation**
- Automatic retention policies
- Easy deletion mechanisms

### **Security**
- Encryption for sensitive data
- Secure credential storage (keyring)
- Audit logging for access tracking

---

## CCPA Compliance

DML Nexus supports CCPA requirements:

- **Right to Know** - This document discloses data practices
- **Right to Delete** - Commands provided above
- **Right to Opt-Out** - Disable optional features
- **Non-Discrimination** - All features available regardless of choices

---

## Security Measures

### **Technical Measures**

- ✅ **Encryption** - AES-256-GCM for sensitive config
- ✅ **Keyring Integration** - OS-level secret storage
- ✅ **Input Sanitization** - OWASP standards
- ✅ **Audit Logging** - Tamper-evident logs
- ✅ **Secure Defaults** - Privacy-preserving defaults

### **Organizational Measures**

- ✅ **Access Controls** - Role-based access
- ✅ **Training** - Developer privacy training
- ✅ **Incident Response** - Security incident procedures
- ✅ **Regular Audits** - Security reviews

---

## International Data Transfers

**If using AI features:**
- Data may be transferred to AI provider servers
- Providers: Google (US), OpenRouter (US)
- Transfers encrypted (HTTPS/TLS)

**We recommend:**
- Review provider privacy policies
- Use mock provider if concerned
- Enable offline mode

---

## Children's Privacy

DML Nexus is **not intended for children under 16**.

- No knowingly collected from children
- If discovered, data will be deleted
- Contact us if concerned

---

## Changes to This Policy

We may update this policy:

- **Notification** - Updated via changelog
- **Effective Date** - Shown at top
- **Review** - Review periodically

---

## Contact Us

**Questions or concerns?**

- **Email:** devmayank.inbox@gmail.com
- **GitHub:** [Open an issue](https://github.com/devmayank-official/dml-nexus/issues)
- **Discussions:** [GitHub Discussions](https://github.com/devmayank-official/dml-nexus/discussions)

---

## Data Processing Agreement (Enterprise)

**For enterprise users:**

Contact us for:
- Data Processing Agreement (DPA)
- Standard Contractual Clauses (SCCs)
- Custom retention policies
- On-premises deployment options

---

*Last Updated: March 7, 2026*  
*Version: 0.1.0*
