"""Check public inventory and the hosted builder's isolated output contracts."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from materialize_articles import Document, PREVIEW_NAMES, ROOT, listing_content

EXCLUDED = PREVIEW_NAMES | {'.git', '.github', '.content-factory', '__pycache__'}


def source_snapshot(root):
    """Hash every source file, leaving out previews, git data and bytecode."""
    snapshot = {}
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if any(part in EXCLUDED for part in relative.parts) or not path.is_file():
            continue
        snapshot[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return snapshot


class ArticleMaterializerTests(unittest.TestCase):
    def test_all_cards_are_readable_without_javascript(self):
        cards = [('Self-care', '<a href="story-' + str(i) + '/"><h3>Story</h3></a>') for i in range(30)]
        doc = Document(listing_content(cards))
        grid = doc.one(lambda node: node.attrs.get('id') == 'cf-article-list')
        anchors = [node for node in doc.nodes if node.tag == 'a' and grid.open_end <= node.start < grid.close_start]
        self.assertEqual(len(anchors), 30)

    def test_hosted_outputs_build_without_recursive_previews(self):
        before = source_snapshot(ROOT)
        for output in ('_cf_native_articles_preview', '_cf_articles_static_preview'):
            with self.subTest(output=output):
                result = subprocess.run([sys.executable, 'scripts/materialize_articles.py', '--output', output], cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                preview = ROOT / output
                self.assertTrue((preview / 'stories/index.html').is_file())
                for excluded in ('_cf_article_preview', '_cf_native_articles_preview', '_cf_articles_static_preview'):
                    self.assertFalse((preview / excluded).exists())
        source = (ROOT / 'stories/index.html').read_text()
        self.assertNotIn('href="example-article/"', source)
        self.assertEqual(source_snapshot(ROOT), before, 'the materializer wrote into the source tree')

    def test_articles_materialize_into_the_preview_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'site'
            shutil.copytree(ROOT, root, ignore=lambda directory, names: [name for name in names if name in EXCLUDED])
            fragment = '<section><h2>Care</h2><p>Take time to rest.</p></section>'
            record = dict(slug='materializer-check', title='Care and connection', category='Wellbeing',
                          author='Tala Thrive', author_slug='tala-thrive', date='2026-01-01',
                          article_html=fragment, structured_data_html='')
            (root / 'data/articles.json').write_text(json.dumps([record]), encoding='utf-8')
            before = source_snapshot(root)
            output = '_cf_articles_static_preview'
            result = subprocess.run([sys.executable, 'scripts/materialize_articles.py', '--output', output],
                                    cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            # Source: every file byte-identical and no new route directory.
            self.assertEqual(source_snapshot(root), before, 'the materializer wrote into the source tree')
            self.assertFalse((root / 'stories/materializer-check').exists())
            # Preview: the new route, its listing card and a matching link inventory.
            preview = root / output
            self.assertTrue((preview / 'stories/materializer-check/index.html').is_file())
            self.assertIn('href="materializer-check/"', (preview / 'stories/index.html').read_text(encoding='utf-8'))
            links = subprocess.run([sys.executable, 'scripts/gen_links.py'], cwd=preview, capture_output=True, text=True, check=True)
            self.assertEqual((preview / 'LINKS.md').read_text(encoding='utf-8'), links.stdout)

    def test_output_cannot_leave_its_owned_namespace(self):
        result = subprocess.run([sys.executable, 'scripts/materialize_articles.py', '--output', '../unrelated-preview'], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('approved isolated preview directory', result.stderr)


if __name__ == '__main__':
    unittest.main()
