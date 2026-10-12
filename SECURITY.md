# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 1.0.x   | :white_check_mark: |
| < 1.0.0 | :x:                |

## Reporting a Vulnerability

Please report security vulnerabilities to **[support@dreamnight.net.cn]**.

**Do NOT** create public GitHub issues for security vulnerabilities.

You should receive a response within 48 hours. If the issue is confirmed,
we will release a patch as soon as possible, depending on complexity.

## Preferred Languages

- English
- 中文 (Chinese)

## Scope Notes

This project only reads a public third-party web page (`aihot.news`) over HTTPS and serves a
read-only dashboard. It holds no credentials, no user data and no database.

Relevant attack surface, if you are auditing:

- HTML parsing in `app/sources.py` — regular expressions over third-party markup
- The optional webhook notifier in `config.json` (`notify.webhook_url`)
- The local HTTP server in `app/server.py`, which binds to `127.0.0.1` unless `PORT` is set

## Disclosure Policy

Once a fix is ready, we will:

1. Release a patch version
2. Publish a security advisory on GitHub
3. Credit the reporter (unless anonymity is requested)
