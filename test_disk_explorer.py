import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from disk_explorer import main, scan, write_report

class DiskTests(unittest.TestCase):
    def test_sizes_nested_excluded_and_cache(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); (root/'node_modules').mkdir(); (root/'node_modules'/'dep').write_bytes(b'x'*17)
            (root/'project').mkdir(); (root/'project'/'nested').mkdir(); (root/'project'/'nested'/'a').write_bytes(b'y'*11)
            (root/'root.txt').write_bytes(b'z'*3)
            result=scan(root)
            self.assertEqual(result['logical_bytes'],31)
            self.assertEqual(result['counts']['files'],3)
            self.assertEqual(result['candidates'][0]['bytes'],17)
            self.assertEqual(scan(root,exclude=['NODE_MODULES'])['logical_bytes'],14)
            self.assertEqual(scan(root,top=1)['files'][0]['bytes'],17)
    def test_symlink_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); (root/'a').write_bytes(b'x')
            try: (root/'loop').symlink_to(root,target_is_directory=True)
            except OSError: self.skipTest('Symlink not permitted')
            result=scan(root); self.assertEqual(result['logical_bytes'],1); self.assertEqual(result['counts']['skipped_links'],1)
    def test_reports_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); result=scan(root)
            for ext in ['json','csv','txt','html']:
                path=root/f'report.{ext}'; write_report(path,result); self.assertGreater(path.stat().st_size,0)
                with self.assertRaises(FileExistsError): write_report(path,result)
    def test_file_root_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'file'; path.touch()
            with self.assertRaises(ValueError): scan(path)

    def test_html_escapes_private_path(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            result = scan(root)
            result['root'] = '<script>alert(1)</script>'
            path = root / 'report.html'
            write_report(path, result)
            self.assertIn('&lt;script&gt;', path.read_text(encoding='utf-8'))
            self.assertNotIn('<script>', path.read_text(encoding='utf-8'))

    def test_empty_root(self):
        with tempfile.TemporaryDirectory() as t:
            result = scan(t)
            self.assertEqual(result['logical_bytes'], 0)
            self.assertEqual(result['counts']['files'], 0)

    def test_interactive_reprompts_for_missing_directory(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            with patch('sys.argv', ['disk_explorer.py', '--interactive']), patch('builtins.input', side_effect=[str(root/'missing'), str(root), '']), patch('sys.stdout'), patch('sys.stderr') as err:
                self.assertEqual(main(), 0)
                self.assertIn('Invalid folder', ''.join(str(c) for c in err.write.call_args_list))

    def test_interactive_empty_uses_home(self):
        with tempfile.TemporaryDirectory() as t:
            with patch('sys.argv', ['disk_explorer.py', '--interactive']), patch('disk_explorer.Path.home', return_value=Path(t)), patch('builtins.input', side_effect=['', '']), patch('sys.stdout'), patch('sys.stderr'):
                self.assertEqual(main(), 0)

    def test_interactive_cancel(self):
        with patch('sys.argv', ['disk_explorer.py', '--interactive']), patch('builtins.input', side_effect=KeyboardInterrupt), patch('sys.stdout'):
            self.assertEqual(main(), 130)

if __name__=='__main__': unittest.main()
