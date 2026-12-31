"""Small tracked-file preflight, not a replacement for a full history scanner."""
import re
import subprocess
from pathlib import Path

PATTERNS = {
    'OpenAI-like key': re.compile(rb'\bsk-[A-Za-z0-9_-]{20,}\b'),
    'GitHub-like token': re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b'),
    'AWS-like access key': re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'Private key block': re.compile(rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----'),
}


def main() -> int:
    root = Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip())
    paths = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z']).split(b'\0')
    findings = []
    for raw in filter(None, paths):
        relative = raw.decode('utf-8', errors='surrogateescape')
        path = root / relative
        if path.name == '.env' or (path.name.startswith('.env.') and path.name != '.env.example'):
            findings.append((relative, 'Tracked environment file'))
        if not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        if b'\0' in data:  # Only text files in this lightweight scan.
            continue
        for label, pattern in PATTERNS.items():
            if pattern.search(data):
                findings.append((relative, label))
    if findings:
        for path, label in findings:
            print(f'REVIEW: {path}: {label}')  # Never print the matched secret.
        return 1
    print('No common secret patterns found in tracked text files (not a full security audit).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
