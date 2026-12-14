from __future__ import annotations

import ast
import re
from typing import Dict, List, Optional

try:
    from .models import RepoFile, FunctionUnit
except ImportError:
    from models import RepoFile, FunctionUnit

try:
    import tree_sitter_languages  # type: ignore
except ImportError:
    tree_sitter_languages = None

class FunctionExtractor:
    """
    Extracts functions, methods, lambdas, and decorators using ASTs first,
    falling back to language-specific regex scanners when parsing fails.
    """

    @classmethod
    def extract(cls, repo_file: RepoFile) -> List[FunctionUnit]:
        lang = repo_file.language
        if not lang or not repo_file.content.strip():
            return []

        if lang == "python":
            try:
                return cls._extract_python_ast(repo_file)
            except SyntaxError:
                return cls._extract_python_regex_fallback(repo_file)

        if tree_sitter_languages is not None:
            try:
                units = cls._extract_tree_sitter_ast(repo_file)
                if units:
                    return units
            except Exception:
                pass

        if lang in {"javascript", "typescript", "java", "csharp", "go", "php"}:
            return cls._extract_brace_language_regex(repo_file)
        if lang == "ruby":
            return cls._extract_ruby_regex(repo_file)
        return []

    @staticmethod
    def _extract_python_ast(repo_file: RepoFile) -> List[FunctionUnit]:
        source = repo_file.content
        lines = source.splitlines()
        tree = ast.parse(source, filename=repo_file.path)
        units: List[FunctionUnit] = []

        class Visitor(ast.NodeVisitor):
            def __init__(self) -> None:
                self.class_stack: List[str] = []

            def visit_ClassDef(self, node: ast.ClassDef) -> None:
                self.class_stack.append(node.name)
                self.generic_visit(node)
                self.class_stack.pop()

            def _record_func(
                self, node: ast.FunctionDef | ast.AsyncFunctionDef, kind: str
            ) -> None:
                decorator_lines: List[str] = []
                start_line = node.lineno
                for dec in node.decorator_list:
                    dec_start = getattr(dec, "lineno", node.lineno)
                    dec_end = getattr(dec, "end_lineno", dec_start)
                    start_line = min(start_line, dec_start)
                    decorator_lines.append("\n".join(lines[dec_start - 1 : dec_end]))

                end_line = getattr(node, "end_lineno", node.lineno)
                params_str = ast.unparse(node.args) if hasattr(ast, "unparse") else ""
                body_text = "\n".join(lines[start_line - 1 : end_line])

                units.append(
                    FunctionUnit(
                        file_path=repo_file.path,
                        language="python",
                        name=node.name,
                        kind=kind,
                        start_line=start_line,
                        end_line=end_line,
                        params=params_str,
                        decorators=decorator_lines,
                        body=body_text,
                        enclosing_class=self.class_stack[-1] if self.class_stack else None,
                    )
                )
                self.generic_visit(node)

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                kind = "method" if self.class_stack else "function"
                self._record_func(node, kind)

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                kind = "method" if self.class_stack else "function"
                self._record_func(node, kind)

            def visit_Lambda(self, node: ast.Lambda) -> None:
                start_line = node.lineno
                end_line = getattr(node, "end_lineno", start_line)
                params_str = ast.unparse(node.args) if hasattr(ast, "unparse") else ""
                body_text = "\n".join(lines[start_line - 1 : end_line])
                units.append(
                    FunctionUnit(
                        file_path=repo_file.path,
                        language="python",
                        name=f"<lambda@L{start_line}>",
                        kind="lambda",
                        start_line=start_line,
                        end_line=end_line,
                        params=params_str,
                        decorators=[],
                        body=body_text,
                        enclosing_class=self.class_stack[-1] if self.class_stack else None,
                    )
                )
                self.generic_visit(node)

        Visitor().visit(tree)
        return units

    @staticmethod
    def _extract_tree_sitter_ast(repo_file: RepoFile) -> List[FunctionUnit]:
        lang_map = {
            "javascript": "javascript",
            "typescript": "typescript",
            "java": "java",
            "csharp": "c_sharp",
            "go": "go",
            "ruby": "ruby",
            "php": "php",
        }
        ts_lang = lang_map.get(repo_file.language or "")
        if not ts_lang:
            return []
        parser = tree_sitter_languages.get_parser(ts_lang)
        source_bytes = repo_file.content.encode("utf-8", errors="replace")
        tree = parser.parse(source_bytes)
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []

        func_node_types = {
            "function_declaration",
            "function_expression",
            "arrow_function",
            "method_definition",
            "method_declaration",
            "constructor_declaration",
            "local_function_statement",
            "lambda_expression",
            "method",
        }

        def walk(node, current_class: Optional[str] = None) -> None:
            if node.type in {"class_declaration", "class_definition", "class"}:
                name_node = node.child_by_field_name("name")
                if name_node:
                    current_class = source_bytes[name_node.start_byte : name_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )

            if node.type in func_node_types:
                start_line = node.start_point[0] + 1
                end_line = node.end_point[0] + 1
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = source_bytes[name_node.start_byte : name_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )
                else:
                    name = f"<anonymous@L{start_line}>"
                params_node = node.child_by_field_name("parameters")
                params = (
                    source_bytes[params_node.start_byte : params_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )
                    if params_node
                    else ""
                )
                body_text = "\n".join(lines[start_line - 1 : end_line])
                kind = "lambda" if "lambda" in node.type or "arrow" in node.type else (
                    "method" if current_class else "function"
                )
                units.append(
                    FunctionUnit(
                        file_path=repo_file.path,
                        language=repo_file.language or "",
                        name=name,
                        kind=kind,
                        start_line=start_line,
                        end_line=end_line,
                        params=params,
                        decorators=[],
                        body=body_text,
                        enclosing_class=current_class,
                    )
                )

            for child in node.children:
                walk(child, current_class)

        walk(tree.root_node)
        return units

    @staticmethod
    def _extract_python_regex_fallback(repo_file: RepoFile) -> List[FunctionUnit]:
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []
        def_re = re.compile(r"^(\s*)(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)")
        idx = 0
        while idx < len(lines):
            match = def_re.match(lines[idx])
            if not match:
                idx += 1
                continue
            indent = len(match.group(1))
            name = match.group(2)
            params = match.group(3)
            start_line = idx + 1
            decorators: List[str] = []
            back = idx - 1
            while back >= 0 and lines[back].strip().startswith("@"):
                decorators.insert(0, lines[back].strip())
                start_line = back + 1
                back -= 1

            end_idx = idx + 1
            while end_idx < len(lines):
                stripped = lines[end_idx].strip()
                if stripped and not stripped.startswith("#"):
                    cur_indent = len(lines[end_idx]) - len(lines[end_idx].lstrip())
                    if cur_indent <= indent:
                        break
                end_idx += 1

            units.append(
                FunctionUnit(
                    file_path=repo_file.path,
                    language="python",
                    name=name,
                    kind="function",
                    start_line=start_line,
                    end_line=end_idx,
                    params=params,
                    decorators=decorators,
                    body="\n".join(lines[start_line - 1 : end_idx]),
                )
            )
            idx = end_idx
        return units

    @staticmethod
    def _extract_brace_language_regex(repo_file: RepoFile) -> List[FunctionUnit]:
        """Language-specific regex + brace-balance extractor for JS/TS/Java/C#/Go/PHP."""
        lang = repo_file.language or ""
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []

        patterns_by_lang: Dict[str, re.Pattern[str]] = {
            "javascript": re.compile(
                r"(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)|"
                r"(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>|"
                r"^\s*(?:async\s+)?([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{\s*$"
            ),
            "typescript": re.compile(
                r"(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*(?:<[^>]+>)?\s*\(([^)]*)\)|"
                r"(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+)?=\s*(?:async\s+)?\(([^)]*)\)\s*(?::[^=]+)?=>|"
                r"^\s*(?:public|private|protected|static|async|\s)*([A-Za-z_$][\w$]*)\s*(?:<[^>]+>)?\s*\(([^)]*)\)\s*(?::.*)?\{\s*$"
            ),
            "java": re.compile(
                r"^\s*(?:public|private|protected|static|final|synchronized|abstract|\s)+"
                r"(?:<[^>]+>\s+)?[\w<>\[\], ?]+\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:throws\s+[\w.,\s]+)?\{"
            ),
            "csharp": re.compile(
                r"^\s*(?:public|private|protected|internal|static|async|virtual|override|\s)+"
                r"[\w<>\[\], ?]+\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*\{"
            ),
            "go": re.compile(
                r"^\s*func\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)\s*\(([^)]*)\)"
            ),
            "php": re.compile(
                r"^\s*(?:public|private|protected|static|\s)*function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)"
            ),
        }

        sig_re = patterns_by_lang.get(lang)
        if not sig_re:
            return units

        control_keywords = {"if", "for", "while", "switch", "catch", "else", "try"}

        for i, line in enumerate(lines):
            m = sig_re.search(line)
            if not m:
                continue
            groups = [g for g in m.groups() if g is not None]
            name = groups[0] if groups else f"<anon@L{i + 1}>"
            params = groups[1] if len(groups) > 1 else ""
            if name in control_keywords:
                continue

            start_line = i + 1
            decorators: List[str] = []
            back = i - 1
            while back >= 0 and lines[back].strip().startswith(("@", "[")):
                decorators.insert(0, lines[back].strip())
                start_line = back + 1
                back -= 1

            brace_depth = 0
            opened = False
            end_line = i + 1
            for j in range(i, len(lines)):
                brace_depth += lines[j].count("{") - lines[j].count("}")
                if lines[j].count("{") > 0:
                    opened = True
                end_line = j + 1
                if opened and brace_depth <= 0:
                    break

            units.append(
                FunctionUnit(
                    file_path=repo_file.path,
                    language=lang,
                    name=name,
                    kind="function",
                    start_line=start_line,
                    end_line=end_line,
                    params=params,
                    decorators=decorators,
                    body="\n".join(lines[start_line - 1 : end_line]),
                )
            )
        return units

    @staticmethod
    def _extract_ruby_regex(repo_file: RepoFile) -> List[FunctionUnit]:
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []
        def_re = re.compile(r"^\s*def\s+([A-Za-z_]\w*[!?=]?)(?:\(([^)]*)\))?")
        for i, line in enumerate(lines):
            m = def_re.match(line)
            if not m:
                continue
            name = m.group(1)
            params = m.group(2) or ""
            end_line = len(lines)
            for j in range(i + 1, len(lines)):
                if re.match(r"^\s*end\b", lines[j]):
                    end_line = j + 1
                    break
            units.append(
                FunctionUnit(
                    file_path=repo_file.path,
                    language="ruby",
                    name=name,
                    kind="function",
                    start_line=i + 1,
                    end_line=end_line,
                    params=params,
                    decorators=[],
                    body="\n".join(lines[i:end_line]),
                )
            )
        return units


