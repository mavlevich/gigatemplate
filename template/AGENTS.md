# Engineering rules

Run `make check` before you report that work is done. CI runs it too, together
with the Git hooks on all files, `make secrets` and, when dependencies change, `make audit`.

1. Report only what you ran. Name the command and its result, and say what you did not run.
2. One pull request solves one task.
3. Do not touch other people's uncommitted changes. Only the repository owner merges.
4. New behavior comes with a test. A bug fix comes with a test that fails without the fix.
5. A skipped or expected-to-fail test is a failure. Do not hide errors to get a green run.
6. A suppressed warning names the rule code and the reason.
7. Tests do not use the network, production data or real secrets.
8. Secrets in settings use `SecretStr`. Their values never reach logs or error messages. Log an
   error with `log.exception` or `exc_info=error`, never as text.
9. Change dependencies on purpose: edit `pyproject.toml`, run `make lock` and `make audit`.
   Remove unused code and packages. An exception in `[tool.vulture]` needs a framework that
   calls the code by name, and names only that code. Never add one just to get a green run.
10. Documents describe what exists. Mark plans as plans.

Files for single tools, such as `CLAUDE.md`, contain only a reference to this file.
