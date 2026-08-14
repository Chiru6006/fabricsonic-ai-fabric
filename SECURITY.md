# Security Policy

This is a personal portfolio/learning project, not a production system.

- No credentials, API keys, or secrets are committed to this repository.
  Any credential needed to run parts of this project (e.g. an LLM API key
  for a future agent extension) must be supplied via environment variables.
- The fault-injection module (`fault-injection/planner.py`) defaults
  `execute=False` everywhere and never runs commands against a real device
  from automated code paths — see that module's docstring.
- If you find a security issue in this project, please open a GitHub issue;
  there is no bug bounty as this is not a production system.
