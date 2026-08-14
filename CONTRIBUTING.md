# Contributing

This started as a personal portfolio project but PRs are welcome.

1. Fork and branch from `main`.
2. Run the test suite before opening a PR:
   ```bash
   python3 -m pytest tests/ -v
   cd ai-agent && python3 -m pytest tests/ -v
   cd sai && g++ -std=c++17 -I include -I include/upstream -o sai_harness src/sai_harness.cpp && ./sai_harness
   ```
3. Run `flake8` on any Python you touch (see `.github/workflows/ci.yml` for the exact invocation).
4. Keep the EXECUTED / DECLARATIVE / SIMULATED distinction honest in any new docs or code
   comments — see the root README's "Honesty / Scope Boundary" section.
