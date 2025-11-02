import pandas as pd
import re
import os

# -------------------- Common Functions --------------------
def extract_city(institute_name, is_pharmacy=False):
    patterns = [
        r",\s*([^,]+)$",
        r"Dist\.\s*([^\s,]+)",
        r"Tal\.\s*([^\s,]+)",
        r"in\s*([^\s,]+)",
        r"at\s*([^\s,]+)",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, institute_name)
        if match:
            return match.group(1).strip()
    
    cities = ["Mumbai", "Pune", "Nagpur", "Nashik", "Aurangabad", "Kolhapur", 
             "Solapur", "Amravati", "Sangli", "Ahmednagar", "Jalgaon", "Latur"]
    
    for city in cities:
        if city in institute_name:
            return city
    
    return "Other"

# -------------------- Data Loading Functions --------------------
def load_engineering_data(cap_round):
    files = {
        "CAP 1": "data/capround1.csv",
        "CAP 2": "data/capround2.csv",
        "CAP 3": "data/capround3.csv"
    }
    try:
        df = pd.read_csv(files[cap_round], encoding="utf-8")
    except:
        df = pd.read_csv(files[cap_round], encoding="latin1")
    
    df.columns = df.columns.str.replace("\n", " ").str.strip()
    
    column_mapping = {
        "Sr. No": "Rank",
        "All India Merit": "Score",
        "Choice Code": "College_Code",
        "Institute Name": "Institute",
        "Course Name": "Course",
        "Exam(JEE/ MHT-CET)": "Exam",
        "Seat Type": "Seat_Type",
    }
    df = df.rename(columns=column_mapping)
    
    df["Percentile"] = df["Score"].str.extract(r'\((\d+\.\d+)\)').astype(float)
    df["City"] = df["Institute"].apply(lambda x: extract_city(x))
    df["Exam"] = df["Exam"].replace({"JEE(Main)": "JEE"})
    
    return df[["Institute", "Course", "Percentile", "Exam", "Seat_Type", "City"]].dropna()

def load_pharmacy_data(cap_round):
    files = {
        "CAP 1": "data/P_cap1.csv",
        "CAP 2": "data/p_cap2.csv",
        "CAP 3": "data/P_cap3.csv"
    }
    try:
        df = pd.read_csv(files[cap_round], encoding="utf-8")
    except:
        df = pd.read_csv(files[cap_round], encoding="latin1")
    
    df.columns = df.columns.str.replace("\n", " ").str.strip()
    
    column_mapping = {
        "Sr. No": "Rank",
        "All India Merit (NEET Score)": "NEET_Score",
        "Choice Code": "College_Code",
        "Institute Name": "Institute",
        "Course Name": "Course"
    }
    df = db.rename(columns=column_mapping)
    
    df[["Rank", "Percentile"]] = df["NEET_Score"].str.extract(r'(\d+)\s*\((\d+\.\d+)\)')
    df["Rank"] = df["Rank"].astype(int)
    df["Percentile"] = df["Percentile"].astype(float)
    df["City"] = df["Institute"].apply(lambda x: extract_city(x, True))
    
    return df[["Institute", "City", "Percentile", "Rank", "College_Code", "Course"]]

def load_csv_data(path):
    if not os.path.exists(path):
        return pd.DataFrame({
            "Institute": ["Sample IIIT", "Sample NIT"],
            "Branch": ["Computer Science", "Electrical"],
            "Closing Rank": [10000, 20000],
            "Category": ["OPEN", "OBC-NCL"],
            "Gender": ["Gender-Neutral", "Female-only"],
        })
    try:
        return pd.read_csv(path)
    except Exception as e:
        return pd.DataFrame()

def load_all_cap_data():
    IIIT_CAP_PATHS = {
        "CAP Round 1": "data/IIITcap1.csv",
        "CAP Round 2": "data/IIITcap2.csv",
        "CAP Round 3": "data/IIITcap3.csv",
    }

    NIT_CAP_PATHS = {
        "CAP Round 1": "data/nitcap1.csv",
        "CAP Round 2": "data/nitcap2.csv",
        "CAP Round 3": "data/nitcap3.csv",
        "CAP Round 4": "data/nitcap4.csv",
        "CAP Round 5": "data/nitcap5.csv",
    }
    
    iiit_data = {}
    nit_data = {}
    
    for round_name, path in IIIT_CAP_PATHS.items():
        df = load_csv_data(path)
        if not df.empty:
            iiit_data[round_name] = df
    
    for round_name, path in NIT_CAP_PATHS.items():
        df = load_csv_data(path)
        if not df.empty:
            nit_data[round_name] = df
    
    return iiit_data, nit_data