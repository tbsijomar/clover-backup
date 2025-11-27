"""
Code analysis script to identify unused imports, variables, and functions
"""
import ast
import os
from pathlib import Path
from collections import defaultdict
import json


class CodeAnalyzer(ast.NodeVisitor):
    """AST visitor to analyze Python code"""

    def __init__(self, filename):
        self.filename = filename
        self.imports = {}  # {name: lineno}
        self.from_imports = {}  # {name: (module, lineno)}
        self.definitions = {}  # {name: lineno}
        self.usages = set()  # {name}
        self.todos = []  # [(lineno, text)]
        self.functions = {}  # {name: lineno}
        self.classes = {}  # {name: lineno}
        self.current_scope = []

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name.split('.')[0]
            self.imports[name] = node.lineno
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            for alias in node.names:
                name = alias.asname if alias.asname else alias.name
                self.from_imports[name] = (node.module, node.lineno)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        # Only track top-level functions
        if len(self.current_scope) == 0:
            self.functions[node.name] = node.lineno
            self.definitions[node.name] = node.lineno
        self.current_scope.append(node.name)
        self.generic_visit(node)
        self.current_scope.pop()

    def visit_AsyncFunctionDef(self, node):
        if len(self.current_scope) == 0:
            self.functions[node.name] = node.lineno
            self.definitions[node.name] = node.lineno
        self.current_scope.append(node.name)
        self.generic_visit(node)
        self.current_scope.pop()

    def visit_ClassDef(self, node):
        if len(self.current_scope) == 0:
            self.classes[node.name] = node.lineno
            self.definitions[node.name] = node.lineno
        self.current_scope.append(node.name)
        self.generic_visit(node)
        self.current_scope.pop()

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.usages.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        # Track attribute access on imported modules
        if isinstance(node.value, ast.Name):
            self.usages.add(node.value.id)
        self.generic_visit(node)


def analyze_file(filepath):
    """Analyze a single Python file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse AST
        tree = ast.parse(content, filename=str(filepath))
        analyzer = CodeAnalyzer(str(filepath))
        analyzer.visit(tree)

        # Find TODOs in comments
        for lineno, line in enumerate(content.split('\n'), 1):
            if any(keyword in line for keyword in ['TODO', 'FIXME', 'XXX', 'HACK', 'DEPRECATED']):
                analyzer.todos.append((lineno, line.strip()))

        # Find unused imports
        unused_imports = []
        for name, lineno in analyzer.imports.items():
            if name not in analyzer.usages and not name.startswith('_'):
                unused_imports.append((name, lineno, 'import'))

        for name, (module, lineno) in analyzer.from_imports.items():
            if name not in analyzer.usages and not name.startswith('_'):
                unused_imports.append((name, lineno, f'from {module}'))

        # Find unused functions (heuristic: not in usages and not special methods)
        unused_functions = []
        for name, lineno in analyzer.functions.items():
            if (name not in analyzer.usages and
                not name.startswith('_') and
                name not in ['main', 'root', 'health_check', 'service_info']):
                unused_functions.append((name, lineno))

        return {
            'unused_imports': unused_imports,
            'unused_functions': unused_functions,
            'todos': analyzer.todos,
            'total_imports': len(analyzer.imports) + len(analyzer.from_imports),
            'total_functions': len(analyzer.functions),
            'total_classes': len(analyzer.classes)
        }
    except SyntaxError as e:
        return {'error': f'Syntax error: {e}'}
    except Exception as e:
        return {'error': f'Error: {e}'}


def analyze_directory(root_path):
    """Analyze all Python files in a directory"""
    results = {}

    root = Path(root_path)
    for py_file in root.rglob('*.py'):
        # Skip __pycache__ and virtual environments
        if '__pycache__' in str(py_file) or 'venv' in str(py_file) or '.venv' in str(py_file):
            continue

        rel_path = py_file.relative_to(root)
        results[str(rel_path)] = analyze_file(py_file)

    return results


def generate_report(results):
    """Generate a human-readable report"""
    report = []
    report.append("=" * 80)
    report.append("CODE ANALYSIS REPORT")
    report.append("=" * 80)
    report.append("")

    # Summary statistics
    total_files = len(results)
    files_with_unused = sum(1 for r in results.values()
                           if 'error' not in r and
                           (r['unused_imports'] or r['unused_functions']))
    total_todos = sum(len(r.get('todos', [])) for r in results.values() if 'error' not in r)

    report.append(f"Total files analyzed: {total_files}")
    report.append(f"Files with unused code: {files_with_unused}")
    report.append(f"Total TODO/FIXME comments: {total_todos}")
    report.append("")

    # Detailed findings
    report.append("=" * 80)
    report.append("DETAILED FINDINGS")
    report.append("=" * 80)
    report.append("")

    for filepath in sorted(results.keys()):
        result = results[filepath]

        if 'error' in result:
            report.append(f"\n{filepath}:")
            report.append(f"  ERROR: {result['error']}")
            continue

        has_issues = (result['unused_imports'] or
                     result['unused_functions'] or
                     result['todos'])

        if not has_issues:
            continue

        report.append(f"\n{filepath}:")
        report.append(f"  Total imports: {result['total_imports']}")
        report.append(f"  Total functions: {result['total_functions']}")
        report.append(f"  Total classes: {result['total_classes']}")

        if result['unused_imports']:
            report.append(f"\n  UNUSED IMPORTS ({len(result['unused_imports'])}):")
            for name, lineno, import_type in sorted(result['unused_imports'], key=lambda x: x[1]):
                report.append(f"    Line {lineno}: {name} ({import_type})")

        if result['unused_functions']:
            report.append(f"\n  POTENTIALLY UNUSED FUNCTIONS ({len(result['unused_functions'])}):")
            for name, lineno in sorted(result['unused_functions'], key=lambda x: x[1]):
                report.append(f"    Line {lineno}: {name}")

        if result['todos']:
            report.append(f"\n  TODO/FIXME COMMENTS ({len(result['todos'])}):")
            for lineno, text in sorted(result['todos'])[:10]:  # Limit to first 10
                report.append(f"    Line {lineno}: {text[:80]}")

    return "\n".join(report)


if __name__ == "__main__":
    # Analyze app directory
    print("Analyzing codebase...")
    results = analyze_directory("app")

    # Generate report
    report = generate_report(results)

    # Save report
    with open("code_analysis_report.txt", "w") as f:
        f.write(report)

    print(report)
    print("\n\nReport saved to: code_analysis_report.txt")

    # Save JSON for further processing
    with open("code_analysis_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print("Detailed results saved to: code_analysis_results.json")
