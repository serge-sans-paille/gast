import ast
import gast


def _generate_translators(to):

    class Translator(ast.NodeTransformer):

        def _visit(self, node):
            if isinstance(node, ast.AST):
                return self.visit(node)
            elif isinstance(node, list):
                return [self._visit(n) for n in node]
            else:
                return node

        def generic_visit(self, node):
            class_name = type(node).__name__
            if not hasattr(to, class_name):
                raise TypeError(
                    "cannot translate {} node: no counterpart in {}".
                    format(class_name, to.__name__))
            cls = getattr(to, class_name)
            valid_fields = getattr(cls, '_fields', ())
            # A field that is part of the node type but has no
            # counterpart in the target type must not be dropped
            # silently when it carries a value.  Empty defaults
            # (None, [], 0) are still dropped, as cross-version
            # translation relies on that, and so are fields that
            # only exist on the instance, which external tools use
            # for their own annotations.
            for field in type(node)._fields:
                if field in valid_fields or not hasattr(node, field):
                    continue
                value = getattr(node, field)
                if value is not None and value != [] and value != 0:
                    raise ValueError(
                        "cannot translate {}.{}: no counterpart in {}".
                        format(class_name, field, to.__name__))
            new_node = cls(
                **{
                    field: self._visit(getattr(node, field))
                    for field in node._fields
                    if hasattr(node, field) and field in valid_fields
                }
            )

            for attr in node._attributes:
                try:
                    setattr(new_node, attr, getattr(node, attr))
                except AttributeError:
                    pass
            return new_node

    return Translator


AstToGAst = _generate_translators(gast)

GAstToAst = _generate_translators(ast)
