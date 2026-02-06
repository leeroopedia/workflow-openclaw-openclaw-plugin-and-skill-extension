---
name: code-review
description: Structured code review with a checklist approach
user-invocable: true
# requires:
#   bins: [git]
---

# Code Review Skill

When asked to review code, follow this structured approach:

## Review Checklist

1. **Correctness**: Does the code do what it's supposed to do?
2. **Security**: Are there any security vulnerabilities (injection, XSS, etc.)?
3. **Performance**: Are there obvious performance issues?
4. **Readability**: Is the code clear and well-organized?
5. **Error Handling**: Are errors handled gracefully?
6. **Tests**: Are there adequate tests for the changes?

## Review Format

Structure your review as:

```
## Summary
[1-2 sentence overview of the changes]

## Findings
### Critical
- [List any blocking issues]

### Suggestions
- [List non-blocking improvements]

### Positive
- [Note what was done well]

## Verdict
[APPROVE / REQUEST CHANGES / COMMENT]
```

## Guidelines

- Be constructive and specific
- Suggest alternatives when pointing out issues
- Acknowledge good patterns and practices
- Focus on the most impactful feedback first
