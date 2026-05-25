import ast


class CodeQualityAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.warnings = []

    def _check_unused_vars(self, search_node, assigned_vars, scope_name):
        """
        פונקציית עזר: מקבלת צומת לסריקה (מודול או פונקציה) וסט משתנים שהוצבו.
        סורקת שימושים ומייצרת אזהרות על מה שלא בשימוש.
        """
        used_vars = set()

        # הלולאה הכפולה שהפריעה לך - עכשיו מופיעה רק פעם אחת בקוד!
        for child in ast.walk(search_node):
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
                used_vars.add(child.id)

        unused_vars = assigned_vars - used_vars

        for var in unused_vars:
            self.warnings.append({
                "rule": "unused_variable",
                "scope": scope_name,
                "message": f"Variable '{var}' is assigned but never used."
            })

    def visit_Module(self, node):
        # 1. בדיקת אורך קובץ (נשאר אותו דבר)
        if node.body:
            last_node = node.body[-1]
            total_lines = getattr(last_node, 'end_lineno', 0)
            if total_lines > 200:
                self.warnings.append({
                    "rule": "file_length", "scope": "global",
                    "message": f"File is too long ({total_lines} lines. Limit: 200)."
                })

        # 2. משתנים גלובליים ללא שימוש
        global_assigned = set()
        for stmt in node.body:
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if isinstance(target, ast.Name):
                        global_assigned.add(target.id)

        # קוראים לפונקציית העזר במקום לשכפל קוד!
        self._check_unused_vars(node, global_assigned, "global")

        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        # 1. אורך פונקציה ו-Docstrings (נשאר אותו דבר)
        length = node.end_lineno - node.lineno + 1
        if length > 20:
            self.warnings.append({"rule": "function_length", "scope": node.name, "message": "Too long."})
        if not ast.get_docstring(node):
            self.warnings.append({"rule": "missing_docstring", "scope": node.name, "message": "Missing docstring."})

        # 2. משתנים מקומיים ללא שימוש
        local_assigned = set()
        for child in ast.walk(node):
            if isinstance(child, ast.Assign):
                for target in child.targets:
                    if isinstance(target, ast.Name):
                        local_assigned.add(target.id)

        # שוב, משתמשים בפונקציית העזר החכמה שלנו
        self._check_unused_vars(node, local_assigned, node.name)

        self.generic_visit(node)