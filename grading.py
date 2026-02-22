import pandas as pd
import numpy as np
from io import BytesIO

# Level 3 questions WITHOUT hints
LEVEL3_QUESTIONS = [
    {"id": 1, "buggy": "a = [1, 2, 3]\nprint(a[3])", "expected_output": "3"},
    {"id": 2, "buggy": "for i in range(5)\n    print(i)", "expected_output": "0\n1\n2\n3\n4"},
    {"id": 3, "buggy": "x = 5\n if x > 2:\n    print(x)", "expected_output": "5"},
    {"id": 4, "buggy": "print('2' + 2)", "expected_output": "4"},
    {"id": 5, "buggy": "my_list = [3, 1, 4, 1, 5]\nmy_list.sort\nprint(my_list[0])", "expected_output": "1"},
    {"id": 6, "buggy": "x = int('3.5')\nprint(x)", "expected_output": "3"},
    {"id": 7, "buggy": "def add(a, b):\n    result = a + b\n\nprint(add(3, 4))", "expected_output": "7"},
    {"id": 8, "buggy": "a = (1, 2, 3)\na.append(4)\nprint(len(a))", "expected_output": "4"},
    {"id": 9, "buggy": "d = {'a': 1, 'b': 2}\nprint(d['c'])", "expected_output": "0"},
    {"id": 10, "buggy": "for i in range(1, 6):\n    if i % 2 = 0:\n        print(i)", "expected_output": "2\n4"},
]

# Level 4 supplier ranking
SUPPLIER_RANKING = {
    "S4": {"rank": 1, "score": 100}, "S5": {"rank": 2, "score": 90},
    "S7": {"rank": 3, "score": 80},  "S9": {"rank": 4, "score": 70},
    "S3": {"rank": 5, "score": 60},  "S2": {"rank": 6, "score": 50},
    "S10": {"rank": 7, "score": 40}, "S6": {"rank": 8, "score": 30},
    "S1": {"rank": 9, "score": 20},  "S8": {"rank": 10, "score": 10},
}

# Department normalization
DEPT_MAP = {
    "hr": "HR", "hr department": "HR", "human resources": "HR", "hr dept": "HR",
    "it": "IT", "it dept": "IT", "information technology": "IT",
    "finance": "Finance", "finance dept": "Finance",
    "sales": "Sales", "sales dept": "Sales",
    "operations": "Operations", "ops": "Operations"
}

def normalize_dept(val):
    if pd.isna(val):
        return ""
    cleaned = str(val).strip().lower()
    return DEPT_MAP.get(cleaned, str(val).strip())

def normalize_date(val):
    if pd.isna(val):
        return ""
    for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%Y/%m/%d"]:
        try:
            return pd.to_datetime(str(val), format=fmt).strftime("%Y-%m-%d")
        except:
            pass
    return str(val).strip()

def normalize_phone(val):
    if pd.isna(val):
        return ""
    import re
    cleaned = re.sub(r'\D', '', str(val))
    return cleaned if len(cleaned) == 10 else ""

def normalize_cell(col, val):
    if col == "dept":
        return normalize_dept(val)
    if col == "hire_date":
        return normalize_date(val)
    if col == "phone":
        return normalize_phone(val)
    if col == "salary":
        try:
            v = float(val)
            return "" if v < 0 else str(int(v))
        except:
            return ""
    if col == "status":
        if pd.isna(val):
            return ""
        return str(val).strip().capitalize()
    if col == "name":
        if pd.isna(val):
            return ""
        return str(val).strip().title()
    if col == "email":
        if pd.isna(val):
            return ""
        email = str(val).strip()
        import re
        if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return email
        return ""
    if pd.isna(val):
        return ""
    return str(val).strip().lower()

def grade_level_1(file_bytes):
    try:
        submitted = pd.read_csv(BytesIO(file_bytes))
    except:
        return 0, {"error": "Invalid CSV"}
    try:
        solution = pd.read_csv("level1_solution.csv")
    except:
        return 0, {"error": "Solution missing"}
    required_cols = set(solution.columns)
    if not required_cols.issubset(set(submitted.columns)):
        return 0, {"error": "Missing columns"}
    submitted = submitted[solution.columns]
    def normalize_df(df):
        df = df.copy()
        for col in df.columns:
            df[col] = df[col].apply(lambda x: normalize_cell(col, x))
        return df
    sub_norm = normalize_df(submitted)
    sol_norm = normalize_df(solution)
    try:
        sub_norm = sub_norm.set_index("emp_id")
        sol_norm = sol_norm.set_index("emp_id")
    except:
        return 0, {"error": "emp_id missing"}
    common_ids = sub_norm.index.intersection(sol_norm.index)
    if len(common_ids) == 0:
        return 0, {"error": "No matches"}
    sub_norm = sub_norm[~sub_norm.index.duplicated(keep="first")]
    sol_norm = sol_norm[~sol_norm.index.duplicated(keep="first")]
    common_ids = sub_norm.index.intersection(sol_norm.index)
    common_cols = [c for c in sol_norm.columns if c in sub_norm.columns]
    sub_vals = sub_norm.loc[common_ids, common_cols].sort_index().values
    sol_vals = sol_norm.loc[common_ids, common_cols].sort_index().values
    matches = int((sub_vals == sol_vals).sum())
    total_cells = len(sol_norm) * len(common_cols)
    coverage = len(common_ids) / len(sol_norm)
    accuracy = (matches / total_cells) * coverage
    score = min(int(accuracy * 100), 100)
    return score, {}

def grade_level_2(file_bytes, file_name="submission.xlsx"):
    try:
        if file_name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(BytesIO(file_bytes))
        else:
            df = pd.read_csv(BytesIO(file_bytes))
    except:
        return 0, {"error": "Could not read file"}
    df.columns = [str(c).strip().lower() for c in df.columns]
    metric_col = next((c for c in df.columns if "metric" in c), None)
    value_col  = next((c for c in df.columns if "value" in c or "answer" in c), None)
    if metric_col is None or value_col is None:
        return 0, {"error": "Must have metric and value columns"}
    df = df[[metric_col, value_col]].dropna(subset=[metric_col])
    df[metric_col] = df[metric_col].astype(str).str.strip().str.lower()
    try:
        base = pd.read_csv("level2_financial_data.csv")
    except:
        return 0, {"error": "Data missing"}
    total_revenue = base["Revenue"].sum()
    total_cost    = base["Cost"].sum()
    profit        = total_revenue - total_cost
    margin        = round(profit / total_revenue * 100, 2)
    avg_rev       = round(base["Revenue"].mean(), 2)
    avg_cost      = round(base["Cost"].mean(), 2)
    base["profit"] = base["Revenue"] - base["Cost"]
    best_month  = base.loc[base["profit"].idxmax(), "Month"]
    worst_month = base.loc[base["profit"].idxmin(), "Month"]
    expected = {
        "total revenue":  (total_revenue, 0.01),
        "total cost":     (total_cost, 0.01),
        "net profit":     (profit, 0.01),
        "profit margin (%)": (margin, 0.1),
        "average monthly revenue": (avg_rev, 1),
        "average monthly cost": (avg_cost, 1),
        "best performing month (highest profit)": (best_month, "exact"),
        "worst performing month (lowest profit)": (worst_month, "exact"),
    }
    matched = 0
    for key, (correct, tol) in expected.items():
        aliases = [key, key.replace(" ", ""), key.split("(")[0].strip()]
        row = df[df[metric_col].isin(aliases)]
        if row.empty:
            continue
        try:
            submitted_val = str(row[value_col].values[0]).strip().replace(",", "")
        except:
            continue
        if tol == "exact":
            if submitted_val.upper() == str(correct).upper():
                matched += 1
        else:
            try:
                submitted_num = float(submitted_val.replace("%", ""))
                if abs(submitted_num - correct) <= tol:
                    matched += 1
            except:
                pass
    score = int((matched / len(expected)) * 100)
    return score, {}

SAFE_BUILTINS = {
    "print": print, "len": len, "range": range,
    "int": int, "float": float, "str": str,
    "list": list, "dict": dict, "set": set, "tuple": tuple,
    "sorted": sorted, "sum": sum, "min": min, "max": max,
}

def run_user_code(code):
    import contextlib, io
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            exec(code, {"__builtins__": SAFE_BUILTINS}, {})
        return "OK", output.getvalue()
    except Exception:
        return "ERROR", ""

def grade_level_3(answers: list):
    correct = 0
    details = []
    for i, q in enumerate(LEVEL3_QUESTIONS):
        user_code = answers[i].strip() if i < len(answers) else ""
        if not user_code:
            details.append({"q": i+1, "result": "No answer"})
            continue
        status, output = run_user_code(user_code)
        expected = q["expected_output"].strip()
        actual = output.strip()
        if status == "OK" and actual == expected:
            correct += 1
            details.append({"q": i+1, "result": "Correct"})
        else:
            details.append({"q": i+1, "result": "Wrong"})
    score = int((correct / len(LEVEL3_QUESTIONS)) * 100)
    return score, details

def grade_level_4(chosen_supplier):
    if chosen_supplier in SUPPLIER_RANKING:
        rank = SUPPLIER_RANKING[chosen_supplier]["rank"]
        score = SUPPLIER_RANKING[chosen_supplier]["score"]
        return score, {"supplier": chosen_supplier, "rank": rank}
    return 0, {"supplier": chosen_supplier, "rank": "Invalid"}

CORRECT_FORECASTS = {13: 81289, 14: 84355, 15: 87421}
TOLERANCE_PCT = 0.05

def grade_level_5(m13, m14, m15, model):
    preds = {13: float(m13), 14: float(m14), 15: float(m15)}
    prediction_score = 0
    for month, pred in preds.items():
        correct = CORRECT_FORECASTS[month]
        tol = correct * TOLERANCE_PCT
        if abs(pred - correct) <= tol:
            prediction_score += 20
    model_score = 40 if model == "Linear Trend" else 0
    total_score = prediction_score + model_score
    return total_score, {}
