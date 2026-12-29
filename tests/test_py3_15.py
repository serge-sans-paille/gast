import unittest

import ast
import gast
import sys

def dump(node):
    return gast.dump(node, show_empty=True)


class Python3_15TestCase(unittest.TestCase):

    def __init__(self, *args, **kwargs):
        unittest.TestCase.__init__(self, *args, **kwargs)
        self.maxDiff = None

    def test_lazy_import(self):
        code = 'lazy import a\nlazy from .b import c as d\nimport e'
        tree = gast.parse(code)
        norm = ("Module(body=[Import(names=[alias(name='a', asname=None)], "
                "is_lazy=1), ImportFrom(module='b', names=[alias(name='c', "
                "asname='d')], level=1, is_lazy=1), Import(names=[alias("
                "name='e', asname=None)], is_lazy=0)], type_ignores=[])")
        self.assertEqual(dump(tree), norm)
        self.assertEqual(gast.unparse(tree).strip(), code)
        self.assertEqual(ast.dump(gast.gast_to_ast(tree)),
                         ast.dump(ast.parse(code)))


if sys.version_info < (3, 15):
    del Python3_15TestCase

if __name__ == '__main__':
    unittest.main()
