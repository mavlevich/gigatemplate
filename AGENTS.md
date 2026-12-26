# Engineering rules

These rules apply to everyone who changes this repository. Other documents link here and
do not repeat them.

Run `make check` before you report that work is done. CI runs it too, together
with the Git hooks on all files, `make secrets` and, when dependencies change, `make audit`.

## Working method

1. Report only what you ran. Name the command and its result, and say what you did not run.
   Check: "Verification" section of the pull request.
2. One pull request solves one task. Agree on scope and acceptance criteria before writing
   code. Check: pull request description.
3. Do not touch other people's uncommitted changes. Only the repository owner merges and
   deploys. Check: review.
4. Documents describe what exists. Mark plans as plans. Check: review.

## Commits, pull requests and text

5. The commit author is the person responsible for the change. Commits and pull requests
   describe only the change: no co-author trailers, tool signatures, "generated with" or
   "requested by" lines, and no links to chats or sessions. Check: review of the commit
   message and pull request description.
6. Write short, plain text. Use a hyphen, comma or period instead of a long dash. No
   emoji, slogans or filler. Check: review.

## Structure

7. Every directory has a concrete purpose now. Documentation and configuration count. Do
   not create packages, services or directories in advance. Check: review.
8. Move project-specific code into shared components only after it has been reused. Generic
   infrastructure and approved profile foundations may come earlier when their purpose is
   concrete and documented. Check: the pull request names the reuse or the purpose.
9. A new profile needs a real project or a stated learning goal, and a maintainer. Check:
   the issue or pull request names both.
10. Each business rule has one authoritative source. Validation at several system
    boundaries is allowed. Check: review.

## Dependencies and tools

11. Start from official documentation and explain any deviation. Check: link in the pull
    request.
12. For each new direct dependency, record its purpose, license, maintenance state and
    security check result. Check: pull request description and dependency audit in CI.
13. Pin tools by version. Pin external GitHub Actions by full commit SHA with the version in
    a comment, as
    [GitHub describes](https://docs.github.com/en/actions/reference/security/secure-use).
    Confirm that the SHA belongs to the action's own repository, not to a fork. Check:
    `tests/test_workflows.py` for the format, review for the origin.
14. Do not claim a speedup without a reproducible measurement: command, versions, machine
    and data. Check: measurement files in the pull request.

## Tests and checks

15. New behavior comes with a test. A bug fix comes with a test that fails without the fix.
    Check: CI and review.
16. Tests do not use real external systems, production data or secrets by default. The tests
    of the template itself only download packages from PyPI and hooks from GitHub. Check:
    created projects block the network in tests.
17. A failed check returns a nonzero exit code. Do not hide CI errors. Critical checks have
    a negative test that proves they can fail. Check: CI and review.
18. Local and CI checks use the same commands. Supported systems are macOS ARM64 and Linux
    AMD64. Check: CI on Linux in a pull request, on both systems on `main` and once a week.
    Before a pull request, run `make check` on a Mac or start CI for the branch by hand.

## Security

19. Keep secrets out of the repository. `.env.example` contains only empty or invented
    values. Check: gitleaks before commit and in CI.
20. Secrets in settings use `SecretStr`. Their values never reach logs or error messages,
    including errors about invalid values. Check: tests in every created project.

## Trust in checks

21. A skipped or expected-to-fail test is a failure. A profile that needs an exception adds
    it with a reason. Check: `template/tests/no_skips.py`.
22. A check that finds nothing to check fails. An unknown setting of a tool fails too. Check:
    `make test-gates`.
23. A suppressed warning names the rule code and the reason. Check: Ruff and ty for the code,
    review for the reason.
24. Temporary files and merge leftovers are not committed. Check: Git hooks and CI.

## Review

25. A branch is reviewed and passes `make check` before a pull request exists. The
    repository owner opens the pull request. By then the branch is one commit with the
    reviewed content. CI runs on the pull request. Before that it can be started by hand for
    a branch on GitHub: `gh workflow run ci.yml --ref <branch>`. Dependabot opens its own
    pull requests, the owner reviews and merges them.
    Check: the owner.
26. Files for single tools, such as `CLAUDE.md`, contain only a reference to this file. Check:
    review.

## Loading this file

Coding agents must load this file before they start work.

- Claude Code reads `AGENTS.md` directly from version 2.1.277, when no `CLAUDE.md` or
  `CLAUDE.local.md` exists in the working directory or above it and the default settings
  are unchanged. Run `/context all` and look under "Memory files". If the file is missing
  there, add a `CLAUDE.md` that contains only `@AGENTS.md`. See the
  [Claude Code documentation](https://code.claude.com/docs/en/memory#agents-md).
- Point other tools to this file. Do not copy the rules.
