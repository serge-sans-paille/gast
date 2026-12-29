import ast
import gast


def _generate_translators(to):

    class Translator(ast.NodeTransformer):

        def _visit(self, node):
            if isinstance(node, ast.AST):
                return self._translate(node)
            elif isinstance(node, list):
                return [self._visit(n) for n in node]
            else:
                return node

        def visit(self, node):
            if isinstance(node, ast.AST):
                return self._translate(node)
            return super(Translator, self).visit(node)

        def generic_visit(self, node):
            return self._translate(node, use_custom_visitor=False)

        def _custom_visitor(self, node):
            return getattr(self, 'visit_' + type(node).__name__, None)

        def _make_frame(self, node):
            class_name = type(node).__name__
            if not hasattr(to, class_name):
                # handle nodes that are not part of the AST
                return None
            cls = getattr(to, class_name)
            valid_fields = getattr(cls, '_fields', ())
            fields = [
                (field, getattr(node, field))
                for field in node._fields
                if hasattr(node, field) and field in valid_fields
            ]
            # node, cls, fields, field index, translated fields.
            # A list frame has node and cls set to None, holds the list
            # values instead of fields, and collects a list.
            return [node, cls, fields, 0, {}]

        def _translate(self, root, use_custom_visitor=True):
            # Translate with an explicit stack instead of recursing once
            # per nesting level.  ast.parse accepts expressions nested
            # thousands of levels deep, while the recursive translator
            # raised RecursionError at a few hundred levels because each
            # level consumed several Python frames (_visit, visit and
            # generic_visit).  Statement bodies are lists, so lists get
            # stack frames too.  Nodes with a dedicated visit_* method
            # are still dispatched to it; such a method may call _visit
            # on its children, which re-enters this loop for the
            # subtree, so Python recursion is then bounded by the
            # nesting of dedicated-visitor nodes rather than by the
            # tree depth.
            if use_custom_visitor:
                visitor = self._custom_visitor(root)
                if visitor is not None:
                    return visitor(root)
            frame = self._make_frame(root)
            if frame is None:
                return None
            stack = [frame]
            # Ids of the nodes and lists on the stack, so that a cyclic
            # tree raises RecursionError as the recursive translator
            # did instead of looping forever.  A subtree shared between
            # siblings is not on the stack twice at once and is still
            # translated once per occurrence, as before.
            active = set([id(root)])
            result = None
            have_result = False
            while stack:
                frame = stack[-1]
                if have_result:
                    if frame[0] is None:
                        frame[4].append(result)
                    else:
                        frame[4][frame[2][frame[3]][0]] = result
                    frame[3] += 1
                    result = None
                    have_result = False
                elif frame[3] < len(frame[2]):
                    if frame[0] is None:
                        value = frame[2][frame[3]]
                    else:
                        value = frame[2][frame[3]][1]
                    if isinstance(value, ast.AST):
                        visitor = self._custom_visitor(value)
                        if visitor is not None:
                            result = visitor(value)
                            have_result = True
                        else:
                            child = self._make_frame(value)
                            if child is None:
                                result = None
                                have_result = True
                            elif id(value) in active:
                                raise RecursionError(
                                    'cyclic AST node %r' % (value,))
                            else:
                                active.add(id(value))
                                stack.append(child)
                    elif isinstance(value, list):
                        if id(value) in active:
                            raise RecursionError('cyclic AST list')
                        active.add(id(value))
                        stack.append([None, None, value, 0, []])
                    else:
                        result = value
                        have_result = True
                elif frame[0] is None:
                    result = frame[4]
                    active.discard(id(frame[2]))
                    stack.pop()
                    have_result = True
                else:
                    node = frame[0]
                    new_node = frame[1](**frame[4])
                    for attr in node._attributes:
                        try:
                            setattr(new_node, attr, getattr(node, attr))
                        except AttributeError:
                            pass
                    active.discard(id(node))
                    stack.pop()
                    result = new_node
                    have_result = True
            return result

    return Translator


AstToGAst = _generate_translators(gast)

GAstToAst = _generate_translators(ast)
