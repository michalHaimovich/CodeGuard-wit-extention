from WarningNodeVisitor import CodeQualityAnalyzer
from fastapi import FastAPI, File, UploadFile, HTTPException
from typing import Annotated
from pydantic import WithJsonSchema
import ast

SafeUploadFile = Annotated[UploadFile, WithJsonSchema({"type": "string", "format": "binary"})]

app = FastAPI()


@app.post("/alerts")
async def analyze_multiple_files(files: list[SafeUploadFile] = File(...)):
    """
    Endpoint לקבלת מספר קבצי קוד, ניתוח איכות, והחזרת דוח מרוכז.
    """
    all_results = []

    # עוברים על כל קובץ שהתקבל בבקשה
    for file in files:
        # טיפול בקבצים שאינם פייתון - במקום לזרוק שגיאה שתעצור הכל, נרשום הערה בדוח
        if not file.filename.endswith(".py"):
            all_results.append({
                "filename": file.filename,
                "status": "error",
                "detail": "Only Python (.py) files are allowed."
            })
            continue  # ממשיכים לקובץ הבא

        try:
            content_bytes = await file.read()
            source_code = content_bytes.decode("utf-8")
            tree = ast.parse(source_code)

            # יצירת סורק *חדש* עבור כל קובץ כדי שהאזהרות לא יתערבבו
            analyzer = CodeQualityAnalyzer()
            analyzer.visit(tree)

            status = "issues_found" if analyzer.warnings else "clean"

            all_results.append({
                "filename": file.filename,
                "status": status,
                "total_warnings": len(analyzer.warnings),
                "warnings": analyzer.warnings
            })

        except UnicodeDecodeError:
            all_results.append({
                "filename": file.filename,
                "status": "error",
                "detail": "File must be a valid UTF-8 text file."
            })
        except SyntaxError as e:
            all_results.append({
                "filename": file.filename,
                "status": "syntax_error",
                "detail": f"Syntax Error at line {e.lineno}: {e.msg}"
            })

    # מחזירים אובייקט JSON שמסכם את כל הריצה
    return {
        "total_files_analyzed": len(files),
        "results": all_results
    }


# return Graph
@app.post('/analyze')
async def return_graph(files: list[SafeUploadFile] = File(...)):
    file_analyzed = await analyze_multiple_files(files)

    #for Bar Graph
    file_names = []
    count_error_per_file = []
    #for pie

    issue_map = {"file_length": 0, "unused_variable":  0, "function_length": 0, "missing_docstring": 0}
    issue_types = []
    count_per_issue = []

    #histograma
    function_map = await extract_function_lengths()
    function_name = list(function_map.keys())
    function_length = list(function_map.values())

    for result in file_analyzed["results"]:
        file_names.append(result["filename"])
        count_error_per_file.append(result.get("total_warnings", 0))
        if "warnings" in result:
            for warn in result["warnings"]:
                issue_map[warn["rule"]] += 1

    issue_types = list(issue_map.keys())
    count_per_issue = list(issue_map.values())





async def extract_function_lengths(files: list[SafeUploadFile] = File(...)) -> dict:
    """
    סורקת קוד מקור ומחזירה מילון של [שם פונקציה : אורך].
    """
    lengths_map = {}
    for file in files:

        content_bytes = await file.read()
        source_code = content_bytes.decode("utf-8")

        # ממירים את הקוד לעץ מחדש (או שאפשר להעביר לעץ קיים אם תרצי לחסוך זמן עיבוד)
        tree = ast.parse(source_code)

        # ast.walk משטח את העץ, אז אנחנו פשוט מחפשים את הצמתים שהם פונקציות
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                length = node.end_lineno - node.lineno + 1

                # טריק קטן: משרשרים את שם הקובץ לשם הפונקציה.
                # ככה אם בשני קבצים שונים יש פונקציה בשם 'main', המילון לא ידרוס את עצמו!
                unique_name = f"{file.filename}::{node.name}"

                lengths_map[unique_name] = length

    return lengths_map