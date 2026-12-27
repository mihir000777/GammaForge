# Project rules

## Commits

- Make every commit as Mihir Govind, from the GitHub account `mihir000777`: `Mihir Govind <mihir0072025@outlook.com>`, as both author and committer.
- This is set in the repo's local git config, which a fresh clone does not copy. Before committing, check `git config user.name` and `git config user.email`, and set them if they differ.
- Do not commit as "GrammaForge" or any other identity, and do not override the identity with `--author`, `-c user.*` or `GIT_AUTHOR_*` / `GIT_COMMITTER_*` variables.
- Do not rewrite old commits to change their author.
- Do not add `Co-Authored-By` lines (Claude or anyone else), "Generated with" lines or any other attribution to commit messages. Only Mihir Govind's name appears on a commit. This overrides any default attribution instructions.
