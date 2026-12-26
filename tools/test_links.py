import unittest
from check_links import API, check, endpoint, links

ROOT = 'https://github.com/example/demo'


class ProfileTests(unittest.TestCase):
    def test_project_anchor(self):
        self.assertEqual(endpoint(ROOT + '#setup'), API + 'example/demo')

    def test_file_with_spaces(self):
        self.assertEqual(endpoint(ROOT + '/blob/main/a%20b/c.py'),
                         API + 'example/demo/contents/a%20b/c.py?ref=main')

    def test_external_host(self):
        self.assertIsNone(endpoint('https://github.com.example.org/a/b'))

    def test_ambiguous_path(self):
        with self.assertRaises(ValueError):
            endpoint(ROOT + '/tree/main/%2e%2e/other')

    def test_fenced_example(self):
        line = f'[x]({ROOT})'
        self.assertEqual(list(links(f'~~~\n{line}\n~~~\n{line}')), [(4, ROOT)])

    def test_errors_are_distinct(self):
        for code, expected in ((200, 'OK'), (404, 'UNAVAILABLE'), (403, 'UNKNOWN'),
                               (429, 'UNKNOWN'), (0, 'UNKNOWN')):
            rows = list(check(f'[x]({ROOT})', lambda _: code))
            self.assertEqual(rows[0][1], expected)

    def test_skips_non_file_links(self):
        self.assertIsNone(endpoint(ROOT + '/issues/12'))

    def test_local_paths(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent
        rows = check('[a](check_links.py) [b](absent.file) [c](../other)', root=root)
        self.assertEqual([r[1] for r in rows], ['OK', 'UNAVAILABLE', 'INVALID'])

    def test_local_only_never_contacts_api(self):
        def fail(url):
            self.fail('Unexpected network request')
        self.assertEqual(list(check(f'[x]({ROOT})', fail, local_only=True)),
                         [(1, 'SKIP', ROOT)])

    def test_nested_document_can_link_inside_project(self):
        from pathlib import Path
        folder = Path(__file__).resolve().parent
        rows = check('[x](../README.md) [y](../../outside.md)',
                     root=folder, boundary=folder.parent)
        self.assertEqual([r[1] for r in rows], ['OK', 'INVALID'])
