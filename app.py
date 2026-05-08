from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file
from flask_bcrypt import Bcrypt
from flask_sqlalchemy import SQLAlchemy
import pandas as pd
import re
import os
import io
from datetime import datetime
import csv

# Initialize extensions
db = SQLAlchemy()
bcrypt = Bcrypt()

# User Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<User {self.username}>'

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
    
    file_path = files.get(cap_round)
    if not file_path or not os.path.exists(file_path):
        # Return sample data if file doesn't exist
        return pd.DataFrame({
            "Institute": ["VJTI Mumbai", "COEP Pune", "SPIT Mumbai", "PICT Pune"],
            "Course": ["Computer Engineering", "Computer Engineering", "IT Engineering", "Computer Engineering"],
            "Percentile": [99.5, 98.7, 97.2, 96.8],
            "Exam": ["MHT CET", "MHT CET", "JEE", "MHT CET"],
            "Seat_Type": ["OPEN", "OBC", "OPEN", "SC"],
            "City": ["Mumbai", "Pune", "Mumbai", "Pune"]
        })
    
    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except:
        try:
            df = pd.read_csv(file_path, encoding="latin1")
        except:
            return pd.DataFrame()
    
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
    
    # Rename columns that exist in the dataframe
    for old_col, new_col in column_mapping.items():
        if old_col in df.columns:
            df = df.rename(columns={old_col: new_col})
    
    if "Score" in df.columns:
        df["Percentile"] = df["Score"].str.extract(r'\((\d+\.\d+)\)').astype(float)
    else:
        df["Percentile"] = 0.0
    
    df["City"] = df["Institute"].apply(lambda x: extract_city(x))
    print(df['City'])
    df.to_csv("institutes_with_city.csv", index=False)
    
    if "Exam" in df.columns:
        df["Exam"] = df["Exam"].replace({"JEE(Main)": "JEE"})
    else:
        df["Exam"] = "MHT CET"
    
    required_columns = ["Institute", "Course", "Percentile", "Exam", "Seat_Type", "City"]
    for col in required_columns:
        if col not in df.columns:
            df[col] = ""
    
    return df[required_columns].dropna()

def load_pharmacy_data(cap_round):
    files = {
        "CAP 1": "data/P_cap1.csv",
        "CAP 2": "data/p_cap2.csv",
        "CAP 3": "data/P_cap3.csv"
    }
    
    file_path = files.get(cap_round)
    if not file_path or not os.path.exists(file_path):
        # Return sample data if file doesn't exist
        return pd.DataFrame({
            "Institute": ["BVP Pune", "SP Pune", "DYP Mumbai"],
            "Course": ["Pharmacy", "Pharm D", "Pharmacy"],
            "Percentile": [95.5, 92.3, 88.7],
            "Rank": [1500, 3500, 6000],
            "College_Code": ["BP101", "SP202", "DP303"],
            "City": ["Pune", "Pune", "Mumbai"]
        })
    
    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except:
        try:
            df = pd.read_csv(file_path, encoding="latin1")
        except:
            return pd.DataFrame()
    
    df.columns = df.columns.str.replace("\n", " ").str.strip()
    
    column_mapping = {
        "Sr. No": "Rank",
        "All India Merit (NEET Score)": "NEET_Score",
        "Choice Code": "College_Code",
        "Institute Name": "Institute",
        "Course Name": "Course"
    }
    
    # Rename columns that exist in the dataframe
    for old_col, new_col in column_mapping.items():
        if old_col in df.columns:
            df = df.rename(columns={old_col: new_col})
    
    if "NEET_Score" in df.columns:
        extracted = df["NEET_Score"].str.extract(r'(\d+)\s*\((\d+\.\d+)\)')
        if not extracted.empty:
            df["Rank"] = extracted[0].fillna(0).astype(int)
            df["Percentile"] = extracted[1].fillna(0.0).astype(float)
        else:
            df["Rank"] = 0
            df["Percentile"] = 0.0
    else:
        df["Rank"] = 0
        df["Percentile"] = 0.0
    
    df["City"] = df["Institute"].apply(lambda x: extract_city(x, True))
    
    required_columns = ["Institute", "City", "Percentile", "Rank", "College_Code", "Course"]
    for col in required_columns:
        if col not in df.columns:
            df[col] = ""
    
    return df[required_columns].dropna()

def load_csv_data(path):
    if not os.path.exists(path):
        return pd.DataFrame({
            "Institute": ["Sample IIIT", "Sample NIT"],
            "Academic Program Name": ["Computer Science", "Electrical Engineering"],
            "Closing Rank": [10000, 20000],
            "Seat Type": ["OPEN", "OBC-NCL"],
            "Gender": ["Gender-Neutral", "Female-only"],
        })
    try:
        return pd.read_csv(path)
    except Exception as e:
        print(f"Error loading {path}: {str(e)}")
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

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///edupredict.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Initialize extensions with app
    db.init_app(app)
    bcrypt.init_app(app)
    
    return app

app = create_app()

# Create tables
with app.app_context():
    db.create_all()

# -------------------- College Data Functions --------------------
def load_college_data():
    colleges = []
    csv_file = r'D:\edupredict_pro\data\btech.xls.csv'
    
    try:
        with open(csv_file, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                # Extract branches from the row
                branches = []
                for key, value in row.items():
                    # Assuming branch columns contain actual branch names
                    if key not in ['Sr No', 'Institute Code', 'Institute Name', 'Status', 'Total Intake', 'Link', 'total Link']:
                        if value and value.strip() and value != 'No branch data available':
                            branches.append(value.strip())
                
                # If no branches found in specific columns, check if there's a 'Branches' column
                if not branches and 'Branches' in row and row['Branches']:
                    branches = [branch.strip() for branch in row['Branches'].split('|') if branch.strip()]
                
                colleges.append({
                    'code': row['Institute Code'],
                    'name': row['Institute Name'],
                    'status': row['Status'],
                    'intake': row['Total Intake'],
                    'link': row['Link'],
                    'branches': branches if branches else ["No branch data available"]
                })
    except Exception as e:
        print(f"Error loading college data: {e}")
        # Return sample data with branches if file reading fails
        colleges = [
            {
                'code': '1002', 
                'name': 'Government College of Engineering, Amravati', 
                'status': 'Government, Autonomous', 
                'intake': '390', 
                'link': 'https://gcoea.ac.in/',
                'branches': ['Civil Engineering', 'Computer Science and Engineering', 'Electrical Engineering', 'Electronics and Telecommunication Engg']
            },
            {
                'code': '1005', 
                'name': 'Sant Gadge Baba Amravati University,Amravati', 
                'status': 'University Department', 
                'intake': '60', 
                'link': 'https://sgbau.ac.in/',
                'branches': ['No branch data available']
            },
        ]
    
    return colleges

# -------------------- Authentication Routes --------------------
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken', 'error')
            return render_template('register.html')
        
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(username=username, email=email, password=hashed_password)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash('Registration failed. Please try again.', 'error')
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

# -------------------- Main Routes --------------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['username'])

@app.route('/engineering')
def engineering():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('engineering.html')

@app.route('/pharmacy')
def pharmacy():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('pharmacy.html')

@app.route('/jee')
def jee():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('jee.html')

@app.route('/analytics')
def analytics():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('analytics.html')

# -------------------- B.Tech Colleges Route --------------------
@app.route('/btech-colleges')
def btech_colleges():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    colleges = load_college_data()
    return render_template('btech.html', colleges=colleges)

# -------------------- API Routes --------------------
@app.route('/api/engineering_data', methods=['POST'])
def api_engineering_data():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    cap_round = data.get('cap_round', 'CAP 1')
    
    try:
        df = load_engineering_data(cap_round)
        return jsonify({
            'success': True,
            'data': df.to_dict('records'),
            'branches': sorted(df['Course'].unique().tolist()) if not df.empty else [],
            'cities': sorted(df['City'].unique().tolist()) if not df.empty else []
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/engineering_predict', methods=['POST'])
def api_engineering_predict():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    cap_round = data.get('cap_round', 'CAP 1')
    percentile = float(data.get('percentile', 0))
    branch = data.get('branch', '')
    exam = data.get('exam', 'MHT CET')
    cities = data.get('cities', [])
    
    try:
        df = load_engineering_data(cap_round)
        if df.empty:
            return jsonify({'success': False, 'error': 'No data available for the selected CAP round'})
        
        filtered = df[
            (df['Percentile'] <= percentile) &
            (df['Course'] == branch) &
            (df['Exam'] == exam)
        ]
        
        if cities:
            filtered = filtered[filtered['City'].isin(cities)]
        
        filtered = filtered.sort_values('Percentile', ascending=False)
        
        return jsonify({
            'success': True,
            'data': filtered.to_dict('records'),
            'count': len(filtered)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/pharmacy_data', methods=['POST'])
def api_pharmacy_data():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    cap_round = data.get('cap_round', 'CAP 1')
    
    try:
        df = load_pharmacy_data(cap_round)
        return jsonify({
            'success': True,
            'data': df.to_dict('records'),
            'courses': sorted(df['Course'].unique().tolist()) if not df.empty else [],
            'cities': sorted(df['City'].unique().tolist()) if not df.empty else []
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/pharmacy_predict', methods=['POST'])
def api_pharmacy_predict():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    cap_round = data.get('cap_round', 'CAP 1')
    percentile = float(data.get('percentile', 0)) if data.get('percentile') else None
    rank = int(data.get('rank', 0)) if data.get('rank') else None
    course = data.get('course', '')
    cities = data.get('cities', [])
    
    try:
        df = load_pharmacy_data(cap_round)
        if df.empty:
            return jsonify({'success': False, 'error': 'No data available for the selected CAP round'})
        
        if rank is not None:
            filtered = df[(df['Rank'] >= rank) & (df['Course'] == course)]
        elif percentile is not None:
            filtered = df[(df['Percentile'] <= percentile) & (df['Course'] == course)]
        else:
            return jsonify({'success': False, 'error': 'Either percentile or rank must be provided'})
        
        if cities:
            filtered = filtered[filtered['City'].isin(cities)]
        
        sort_by = 'Rank' if rank is not None else 'Percentile'
        ascending = bool(rank is not None)
        filtered = filtered.sort_values(sort_by, ascending=ascending)
        
        return jsonify({
            'success': True,
            'data': filtered.to_dict('records'),
            'count': len(filtered)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/jee_predict', methods=['POST'])
def api_jee_predict():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    jee_rank = int(data.get('jee_rank', 25000))
    institute_type = data.get('institute_type', 'Both')
    category = data.get('category', 'OPEN')
    gender = data.get('gender', 'Gender-Neutral')
    branch = data.get('branch', 'Computer Science')
    selected_rounds = data.get('selected_rounds', [])
    
    try:
        iiit_data, nit_data = load_all_cap_data()
        results = {}
        
        if institute_type in ['IIITs', 'Both']:
            iiit_results = {}
            for round_name in selected_rounds:
                if round_name in iiit_data:
                    df = iiit_data[round_name]
                    
                    # Filter based on available columns
                    filtered = df.copy()
                    
                    # Apply category filter if column exists
                    if 'Seat Type' in df.columns:
                        filtered = filtered[filtered['Seat Type'] == category]
                    elif 'Category' in df.columns:
                        filtered = filtered[filtered['Category'] == category]
                    
                    # Apply gender filter if column exists
                    if 'Gender' in df.columns:
                        filtered = filtered[filtered['Gender'] == gender]
                    
                    # Apply rank filter if column exists
                    if 'Closing Rank' in df.columns:
                        filtered = filtered[filtered['Closing Rank'] >= jee_rank]
                    
                    # Apply branch filter
                    if branch != 'All Branches' and 'Academic Program Name' in df.columns:
                        filtered = filtered[
                            filtered['Academic Program Name'].str.contains(branch, case=False, na=False)
                        ]
                    
                    if not filtered.empty:
                        if 'Closing Rank' in filtered.columns:
                            filtered = filtered.sort_values('Closing Rank')
                        iiit_results[round_name] = filtered.to_dict('records')
            
            results['iiit'] = iiit_results
        
        if institute_type in ['NITs', 'Both']:
            nit_results = {}
            for round_name in selected_rounds:
                if round_name in nit_data:
                    df = nit_data[round_name]
                    
                    # Filter based on available columns
                    filtered = df.copy()
                    
                    # Apply category filter if column exists
                    if 'Seat Type' in df.columns:
                        filtered = filtered[filtered['Seat Type'] == category]
                    elif 'Category' in df.columns:
                        filtered = filtered[filtered['Category'] == category]
                    
                    # Apply gender filter if column exists
                    if 'Gender' in df.columns:
                        filtered = filtered[filtered['Gender'] == gender]
                    
                    # Apply rank filter if column exists
                    if 'Closing Rank' in df.columns:
                        filtered = filtered[filtered['Closing Rank'] >= jee_rank]
                    
                    # Apply branch filter
                    if branch != 'All Branches' and 'Academic Program Name' in df.columns:
                        filtered = filtered[
                            filtered['Academic Program Name'].str.contains(branch, case=False, na=False)
                        ]
                    
                    if not filtered.empty:
                        if 'Closing Rank' in filtered.columns:
                            filtered = filtered.sort_values('Closing Rank')
                        nit_results[round_name] = filtered.to_dict('records')
            
            results['nit'] = nit_results
        
        return jsonify({'success': True, 'results': results})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/analytics/engineering', methods=['POST'])
def api_analytics_engineering():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    cap_round = data.get('cap_round', 'CAP 1')
    
    try:
        df = load_engineering_data(cap_round)
        if df.empty:
            return jsonify({'success': False, 'error': 'No data available'})
        
        # Branch distribution
        branch_counts = df['Course'].value_counts().reset_index()
        branch_counts.columns = ['Branch', 'Count']
        
        # City distribution
        city_counts = df['City'].value_counts().reset_index()
        city_counts.columns = ['City', 'Count']
        
        # Percentile statistics by branch
        branch_stats = df.groupby('Course')['Percentile'].agg(['mean', 'min', 'max']).reset_index()
        
        return jsonify({
            'success': True,
            'branch_distribution': branch_counts.to_dict('records'),
            'city_distribution': city_counts.to_dict('records'),
            'branch_stats': branch_stats.to_dict('records'),
            'branches': df['Course'].unique().tolist()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/analytics/pharmacy', methods=['POST'])
def api_analytics_pharmacy():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    cap_round = data.get('cap_round', 'CAP 1')
    
    try:
        df = load_pharmacy_data(cap_round)
        if df.empty:
            return jsonify({'success': False, 'error': 'No data available'})
        
        # Course distribution
        course_counts = df['Course'].value_counts().reset_index()
        course_counts.columns = ['Course', 'Count']
        
        # City distribution
        city_counts = df['City'].value_counts().reset_index()
        city_counts.columns = ['City', 'Count']
        
        # Rank vs Percentile data
        rank_percentile_data = df[['Rank', 'Percentile', 'Course', 'Institute']].to_dict('records')
        
        return jsonify({
            'success': True,
            'course_distribution': course_counts.to_dict('records'),
            'city_distribution': city_counts.to_dict('records'),
            'rank_percentile_data': rank_percentile_data,
            'courses': df['Course'].unique().tolist()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# -------------------- College API Routes --------------------
@app.route('/api/colleges')
def get_colleges():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    colleges = load_college_data()
    return jsonify(colleges)

# -------------------- Export Routes --------------------
@app.route('/api/export/csv', methods=['POST'])
def api_export_csv():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    data = request.get_json()
    records = data.get('records', [])
    filename = data.get('filename', 'results.csv')
    
    if not records:
        return jsonify({'success': False, 'error': 'No data to export'})
    
    try:
        df = pd.DataFrame(records)
        
        # Create in-memory CSV
        output = io.StringIO()
        df.to_csv(output, index=False)
        output.seek(0)
        
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# -------------------- Error Handlers --------------------
@app.errorhandler(404)
def not_found(error):
    if 'user_id' in session:
        return render_template('404.html'), 404
    return redirect(url_for('login'))

@app.errorhandler(500)
def internal_error(error):
    if 'user_id' in session:
        return render_template('500.html'), 500
    return redirect(url_for('login'))

# -------------------- Health Check --------------------
@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'message': 'EduPredict Pro is running'})


@app.route('/quiz')
def quiz():
    if 'user_id' not in session:
        return redirect(url_for('login'))
   
    return render_template('quiz.html')

@app.route('/admission_details')
def admission_details():
    return render_template('admission_details.html')  # or your HTML page name


class CollegeMessage(db.Model):
    __tablename__ = 'college_messages'
    id          = db.Column(db.Integer, primary_key=True)
    college_code= db.Column(db.String(20), nullable=False, index=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    author_name = db.Column(db.String(80), nullable=False)
    role        = db.Column(db.String(20), default='student')   # 'alumni' or 'student'
    batch_year  = db.Column(db.String(10), nullable=True)       # e.g. "2021"
    content     = db.Column(db.Text, nullable=False)
    likes       = db.Column(db.Integer, default=0)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

class MessageLike(db.Model):
    __tablename__ = 'message_likes'
    id         = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey('college_messages.id'))
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'))
    db.UniqueConstraint('message_id', 'user_id', name='unique_like')


import pandas as pd
from datetime import datetime

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(BASE_DIR, 'data', 'btech.xls.csv')

COLLEGES_DF = pd.read_csv(file_path, encoding='utf-8-sig')

# 🔥 CLEAN DATA (IMPORTANT)
COLLEGES_DF = COLLEGES_DF.fillna('')
COLLEGES_DF['Institute Name'] = COLLEGES_DF['Institute Name'].astype(str)
COLLEGES_DF['Institute Code'] = COLLEGES_DF['Institute Code'].astype(str)
@app.route('/alumni-chat')
def alumni_chat():
    colleges = COLLEGES_DF[['Institute Code', 'Institute Name']].to_dict('records')
    return render_template('alumni_chat.html', colleges=colleges)
@app.route('/api/messages/<college_code>', methods=['GET'])
def get_messages(college_code):
    msgs = CollegeMessage.query.filter_by(college_code=college_code)\
               .order_by(CollegeMessage.created_at.asc()).all()
    return jsonify([{
        'id': m.id, 'author': m.author_name, 'role': m.role,
        'batch': m.batch_year, 'text': m.content,
        'likes': m.likes, 'time': m.created_at.strftime('%d %b %Y')
    } for m in msgs])
@app.route('/api/messages/<college_code>', methods=['POST'])
def post_message(college_code):
    data = request.get_json()

    name  = str(data.get('name') or 'Anonymous')[:80]
    role  = str(data.get('role') or 'student')
    batch = str(data.get('batch') or '')[:10]
    text  = str(data.get('text') or '')[:2000]

    msg = CollegeMessage(
        college_code = str(college_code),
        user_id      = session.get('user_id'),
        author_name  = name,
        role         = role,
        batch_year   = batch,
        content      = text
    )

    db.session.add(msg)
    db.session.commit()

    return jsonify({'success': True, 'id': msg.id})
@app.route('/api/messages/like/<int:msg_id>', methods=['POST'])
def like_message(msg_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Login required'}), 401
    existing = MessageLike.query.filter_by(
        message_id=msg_id, user_id=session['user_id']).first()
    msg = CollegeMessage.query.get_or_404(msg_id)
    if existing:
        db.session.delete(existing)
        msg.likes = max(0, msg.likes - 1)
        liked = False
    else:
        db.session.add(MessageLike(message_id=msg_id, user_id=session['user_id']))
        msg.likes += 1
        liked = True
    db.session.commit()
    return jsonify({'likes': msg.likes, 'liked': liked})  
@app.route('/branches')
def branches():
    return render_template('branches.html')

if __name__ == '__main__':
    # Create data directory if it doesn't exist
    os.makedirs('data', exist_ok=True)
    
    # Run the application
    app.run(debug=True, host='0.0.0.0', port=5000)