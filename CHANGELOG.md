# Changelog

## 1.0.0 - 2026-12-13

First release.

- Check relative and root-relative file links, images, reference definitions and HTML `href`/`src`
- Verify heading anchors with GitHub's slug rules, with case-sensitive paths
- `--external` to check `http(s)` URLs in parallel, with retries and `--timeout`
- `--ignore` glob patterns
- `--format text`, `json` or `github` (Actions annotations)
