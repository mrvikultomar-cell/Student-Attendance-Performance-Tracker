
from flask import Flask, request, redirect, url_for, render_template_string, flash
import sqlite3
from datetime import date

app = Flask(__name__)
app.secret_key = "studenttrack123"
DB = "studenttrack.db"

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def setup():
    con = connect()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        semester INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS subjects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
        subject_id INTEGER REFERENCES subjects(id),
        day TEXT NOT NULL,
        status TEXT CHECK(status IN ('Present','Absent')),
        UNIQUE(student_id,subject_id,day)
    );

    CREATE TABLE IF NOT EXISTS marks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
        subject_id INTEGER REFERENCES subjects(id),
        assessment TEXT,
        obtained REAL CHECK(obtained>=0),
        maximum REAL CHECK(maximum>0 AND obtained<=maximum)
    );
    """)

    if con.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        con.executemany(
            "INSERT INTO students(roll,name,department,semester) VALUES(?,?,?,?)",
            [
                ("AIML001","Aarav Sharma","CSE-AIML",3),
                ("AIML002","Diya Patel","CSE-AIML",3),
                ("AIML003","Kabir Verma","CSE-AIML",3),
                ("AIML004","Ananya Singh","CSE-AIML",3),
                ("CSE005","Rohan Gupta","CSE",3),
                ("CSE006","Meera Joshi","CSE",3)
            ])
        con.executemany(
            "INSERT INTO subjects(name) VALUES(?)",
            [("DBMS",),("Python Programming",),("Data Structures",),("Mathematics",)]
        )

        students = con.execute("SELECT id FROM students").fetchall()
        subjects = con.execute("SELECT id FROM subjects").fetchall()

        for i,s in enumerate(students):
            for j,sub in enumerate(subjects):
                for k in range(1,6):
                    status = "Absent" if (i+j+k)%7==0 else "Present"
                    con.execute(
                        "INSERT INTO attendance(student_id,subject_id,day,status) VALUES(?,?,?,?)",
                        (s["id"],sub["id"],f"2026-11-{k:02d}",status)
                    )
                obtained = 12 + ((i*3+j*2)%9)
                con.execute(
                    """INSERT INTO marks
                    (student_id,subject_id,assessment,obtained,maximum)
                    VALUES(?,?,?,?,?)""",
                    (s["id"],sub["id"],"Internal Assessment 1",obtained,25)
                )
    con.commit()
    con.close()

STYLE = """
<style>
*{box-sizing:border-box}
body{margin:0;background:#f2f5fb;color:#1d2b45;font-family:Arial,sans-serif}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:220px;background:#172b50;padding:25px 15px;color:white}
.logo{font-size:23px;font-weight:bold;margin-bottom:8px}
.small{font-size:11px;color:#aabbd6;margin-bottom:35px}
.sidebar a{display:block;color:#e0e9f8;text-decoration:none;padding:13px;margin:5px 0;border-radius:8px}
.sidebar a:hover{background:#34517d}
main{margin-left:220px;padding:30px}
h1{margin:0 0 6px;font-size:27px}
.sub{color:#8491a5;font-size:13px;margin-bottom:25px}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:15px;margin-bottom:20px}
.card,.panel{background:white;border-radius:13px;padding:20px;margin-bottom:18px;box-shadow:0 3px 15px #14284b0c}
.card small{color:#8390a5}
.number{font-size:29px;font-weight:bold;margin-top:12px;color:#3678e5}
h2{font-size:18px}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{text-align:left;padding:12px;border-bottom:1px solid #edf0f5}
th{color:#7b879b;background:#f8faff}
input,select{padding:11px;border:1px solid #d8e0ed;border-radius:7px;width:100%;margin:7px 0}
button,.btn{background:#3477e4;color:white;border:0;padding:11px 17px;border-radius:7px;cursor:pointer;text-decoration:none;display:inline-block}
.delete{background:#ffeaea;color:#b52d2d}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:15px}
.msg{background:#e4f8ed;color:#16764b;padding:12px;border-radius:8px;margin-bottom:15px}
@media(max-width:750px){.sidebar{position:relative;width:auto}.sidebar a{display:inline-block;margin:2px}main{margin:0;padding:15px}.cards{grid-template-columns:1fr 1fr}.grid{grid-template-columns:1fr}}
</style>
"""

def page(title, content):
    return render_template_string("""
    <!DOCTYPE html><html><head><title>StudentTrack</title>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    """+STYLE+"""</head><body>
    <aside class="sidebar">
      <div class="logo">✦ StudentTrack</div>
      <div class="small">COLLEGE MANAGEMENT SYSTEM</div>
      <a href="/">▦ Dashboard</a>
      <a href="/students">♙ Students</a>
      <a href="/attendance">◷ Attendance</a>
      <a href="/marks">▤ Performance</a>
      <a href="/reports">▥ Reports</a>
    </aside>
    <main>
      <h1>"""+title+"""</h1>
      <div class="sub">Student Attendance & Academic Performance Tracker</div>
      {% with messages=get_flashed_messages() %}
      {% for m in messages %}<div class="msg">{{m}}</div>{% endfor %}
      {% endwith %}
      """+content+"""
    </main></body></html>""")

@app.route("/")
def home():
    con=connect()
    total=con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    subjects=con.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
    attendance=con.execute(
        "SELECT ROUND(100.0*SUM(status='Present')/COUNT(*),1) FROM attendance"
    ).fetchone()[0] or 0
    low=con.execute("""
        SELECT COUNT(*) FROM (
          SELECT student_id FROM attendance GROUP BY student_id
          HAVING SUM(status='Present')*100.0/COUNT(*)<75
        )
    """).fetchone()[0]
    top=con.execute("""
        SELECT s.name,ROUND(100.0*SUM(m.obtained)/SUM(m.maximum),1) pct
        FROM students s JOIN marks m ON s.id=m.student_id
        GROUP BY s.id ORDER BY pct DESC LIMIT 5
    """).fetchall()
    con.close()
    return page("Dashboard",render_template_string("""
    <div class="cards">
      <div class="card"><small>TOTAL STUDENTS</small><div class="number">{{total}}</div></div>
      <div class="card"><small>TOTAL SUBJECTS</small><div class="number">{{subjects}}</div></div>
      <div class="card"><small>OVERALL ATTENDANCE</small><div class="number">{{attendance}}%</div></div>
      <div class="card"><small>LOW ATTENDANCE ALERTS</small><div class="number">{{low}}</div></div>
    </div>
    <div class="panel"><h2>Top Performing Students</h2>
    <table><tr><th>Student</th><th>Performance</th></tr>
    {% for s in top %}<tr><td>{{s.name}}</td><td>{{s.pct}}%</td></tr>{% endfor %}
    </table></div>
    <div class="panel"><h2>Quick Actions</h2>
    <a class="btn" href="/students">Add Student</a>
    <a class="btn" href="/attendance">Mark Attendance</a>
    <a class="btn" href="/marks">Enter Marks</a>
    </div>
    """,total=total,subjects=subjects,attendance=attendance,low=low,top=top))

@app.route("/students",methods=["GET","POST"])
def students():
    con=connect()
    if request.method=="POST":
        try:
            con.execute(
                "INSERT INTO students(roll,name,department,semester) VALUES(?,?,?,?)",
                (request.form["roll"],request.form["name"],
                 request.form["department"],request.form["semester"])
            )
            con.commit()
            flash("Student added successfully!")
        except sqlite3.IntegrityError:
            flash("Roll number already exists.")
        con.close()
        return redirect("/students")

    rows=con.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    con.close()
    return page("Student Management",render_template_string("""
    <div class="panel"><h2>Add New Student</h2>
    <form method="post" class="grid">
      <input name="roll" placeholder="Roll Number" required>
      <input name="name" placeholder="Student Name" required>
      <input name="department" placeholder="Department" value="CSE-AIML" required>
      <input name="semester" type="number" placeholder="Semester" value="3" required>
      <button>Add Student</button>
    </form></div>
    <div class="panel"><h2>Student Directory</h2>
    <table><tr><th>Roll</th><th>Name</th><th>Department</th><th>Semester</th><th>Action</th></tr>
    {% for s in rows %}
    <tr><td>{{s.roll}}</td><td>{{s.name}}</td><td>{{s.department}}</td><td>{{s.semester}}</td>
    <td><form method="post" action="/delete/{{s.id}}" onsubmit="return confirm('Delete student?')">
    <button class="delete">Delete</button></form></td></tr>
    {% endfor %}</table></div>
    """,rows=rows))

@app.route("/delete/<int:sid>",methods=["POST"])
def delete(sid):
    con=connect()
    con.execute("DELETE FROM students WHERE id=?",(sid,))
    con.commit()
    con.close()
    flash("Student deleted.")
    return redirect("/students")

@app.route("/attendance",methods=["GET","POST"])
def attendance():
    con=connect()
    if request.method=="POST":
        con.execute("""
        INSERT INTO attendance(student_id,subject_id,day,status)
        VALUES(?,?,?,?)
        ON CONFLICT(student_id,subject_id,day)
        DO UPDATE SET status=excluded.status
        """,(request.form["student"],request.form["subject"],
             request.form["day"],request.form["status"]))
        con.commit()
        con.close()
        flash("Attendance saved successfully!")
        return redirect("/attendance")

    students=con.execute("SELECT * FROM students").fetchall()
    subjects=con.execute("SELECT * FROM subjects").fetchall()
    rows=con.execute("""
      SELECT a.day,s.name student,sub.name subject,a.status
      FROM attendance a JOIN students s ON a.student_id=s.id
      JOIN subjects sub ON a.subject_id=sub.id
      ORDER BY a.id DESC LIMIT 30
    """).fetchall()
    con.close()
    return page("Attendance Management",render_template_string("""
    <div class="panel"><h2>Mark Attendance</h2>
    <form method="post" class="grid">
      <select name="student">{% for s in students %}<option value="{{s.id}}">{{s.roll}} - {{s.name}}</option>{% endfor %}</select>
      <select name="subject">{% for s in subjects %}<option value="{{s.id}}">{{s.name}}</option>{% endfor %}</select>
      <input type="date" name="day" value="{{today}}" required>
      <select name="status"><option>Present</option><option>Absent</option></select>
      <button>Save Attendance</button>
    </form></div>
    <div class="panel"><h2>Recent Attendance</h2>
    <table><tr><th>Date</th><th>Student</th><th>Subject</th><th>Status</th></tr>
    {% for r in rows %}<tr><td>{{r.day}}</td><td>{{r.student}}</td><td>{{r.subject}}</td><td>{{r.status}}</td></tr>{% endfor %}</table></div>
    """,students=students,subjects=subjects,rows=rows,today=date.today().isoformat()))

@app.route("/marks",methods=["GET","POST"])
def marks():
    con=connect()
    if request.method=="POST":
        try:
            obtained=float(request.form["obtained"])
            maximum=float(request.form["maximum"])
            if maximum<=0 or obtained<0 or obtained>maximum:
                raise ValueError()
            con.execute("""
              INSERT INTO marks(student_id,subject_id,assessment,obtained,maximum)
              VALUES(?,?,?,?,?)
            """,(request.form["student"],request.form["subject"],
                 request.form["assessment"],obtained,maximum))
            con.commit()
            flash("Marks saved successfully!")
        except (ValueError,sqlite3.IntegrityError):
            flash("Invalid marks. Check obtained and maximum marks.")
        con.close()
        return redirect("/marks")

    students=con.execute("SELECT * FROM students").fetchall()
    subjects=con.execute("SELECT * FROM subjects").fetchall()
    rows=con.execute("""
      SELECT s.name student,sub.name subject,m.assessment,
      m.obtained,m.maximum,ROUND(100.0*m.obtained/m.maximum,1) pct
      FROM marks m JOIN students s ON m.student_id=s.id
      JOIN subjects sub ON m.subject_id=sub.id ORDER BY m.id DESC
    """).fetchall()
    con.close()
    return page("Academic Performance",render_template_string("""
    <div class="panel"><h2>Enter Assessment Marks</h2>
    <form method="post" class="grid">
      <select name="student">{% for s in students %}<option value="{{s.id}}">{{s.roll}} - {{s.name}}</option>{% endfor %}</select>
      <select name="subject">{% for s in subjects %}<option value="{{s.id}}">{{s.name}}</option>{% endfor %}</select>
      <input name="assessment" value="Internal Assessment 2" required>
      <input type="number" name="obtained" placeholder="Marks Obtained" min="0" step="0.5" required>
      <input type="number" name="maximum" placeholder="Maximum Marks" value="25" min="1" required>
      <button>Save Marks</button>
    </form></div>
    <div class="panel"><h2>Performance Records</h2>
    <table><tr><th>Student</th><th>Subject</th><th>Assessment</th><th>Marks</th><th>Percentage</th></tr>
    {% for r in rows %}<tr><td>{{r.student}}</td><td>{{r.subject}}</td><td>{{r.assessment}}</td><td>{{r.obtained}}/{{r.maximum}}</td><td>{{r.pct}}%</td></tr>{% endfor %}</table></div>
    """,students=students,subjects=subjects,rows=rows))

@app.route("/reports")
def reports():
    con=connect()
    rows=con.execute("""
      SELECT s.roll,s.name,s.department,
      (SELECT ROUND(100.0*SUM(status='Present')/COUNT(*),1)
       FROM attendance a WHERE a.student_id=s.id) attendance,
      (SELECT ROUND(100.0*SUM(obtained)/SUM(maximum),1)
       FROM marks m WHERE m.student_id=s.id) performance
      FROM students s ORDER BY s.name
    """).fetchall()
    con.close()
    return page("Student Reports",render_template_string("""
    <div class="panel"><h2>Attendance & Performance Report</h2>
    <table><tr><th>Roll</th><th>Name</th><th>Department</th><th>Attendance</th><th>Performance</th><th>Alert</th></tr>
    {% for r in rows %}
    <tr><td>{{r.roll}}</td><td>{{r.name}}</td><td>{{r.department}}</td>
    <td>{{r.attendance or 0}}%</td><td>{{r.performance or 0}}%</td>
    <td>{% if r.attendance is not none and r.attendance < 75 %}⚠ Low Attendance{% else %}On Track{% endif %}</td></tr>
    {% endfor %}</table></div>
    """,rows=rows))

if __name__=="__main__":
    setup()
    print("StudentTrack started! Open http://127.0.0.1:5000")
    app.run(debug=False)
