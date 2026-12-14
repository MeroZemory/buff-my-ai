import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def first_quote_paragraphs(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('> '))
    paragraphs, current = [], []
    for line in lines[start:]:
        if not line.startswith('>'):
            break
        text = line[1:].strip()
        if text:
            current.append(text)
        elif current:
            paragraphs.append(' '.join(current))
            current = []
    if current:
        paragraphs.append(' '.join(current))
    return paragraphs


class PublicDocs(unittest.TestCase):
    def test_first_use_paths(self):
        for lang, name in [('ko', 'README.ko.md'), ('en', 'README.md')]:
            document = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('(chat/' + lang + '.md)', document)
            self.assertIn('(SETUP.md)', document)
            self.assertIn('AGENTS.md', document)
            self.assertIn('CLAUDE.md', document)
            self.assertIn('SETUP.md', document.split('> ')[-1])
            chat = (ROOT / 'chat' / (lang + '.md')).read_text(encoding='utf-8')
            self.assertNotRegex(chat, r'\]\(|\{\{|\.py\b|\.md\b')
            self.assertEqual(len(first_quote_paragraphs(ROOT / 'use' / (lang + '.md'))), 2)

    def test_managed_entry_and_workflows(self):
        entry = (ROOT / 'bundle/ENTRY.md').read_text(encoding='utf-8')
        self.assertEqual(entry.count('{{BUNDLE}}'), 1)
        self.assertEqual(entry.count('{{VERIFY}}'), 1)
        workflows = {p.name for p in (ROOT / 'bundle/workflows').glob('*.md')}
        self.assertEqual(workflows, {'choose.md', 'write.md', 'verify.md', 'resume.md'})
        for path in workflows:
            self.assertIn(path, entry)

    def test_local_markdown_links(self):
        for path in [*ROOT.glob('*.md'), *(p for folder in ('use', 'examples', 'evals', 'tests', 'chat', 'bundle', 'install') for p in (ROOT / folder).rglob('*.md'))]:
            for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                parsed = urlsplit(target)
                if parsed.scheme or parsed.netloc:
                    continue
                destination = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
                with self.subTest(source=str(path.relative_to(ROOT)), target=target):
                    self.assertTrue(destination.exists(), f'Missing {destination}')
                    if parsed.fragment and destination.is_file():
                        headings = re.findall(r'^#{1,6}\s+(.+?)\s*#*$', destination.read_text(encoding='utf-8'), re.M)
                        slugs = [re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in headings]
                        self.assertIn(unquote(parsed.fragment), slugs)
