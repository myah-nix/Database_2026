#! /usr/bin/python3
from flask import Flask, render_template, request
from flask_mysqldb import MySQL
from MySQLdb import Error as MySQLError

app = Flask(__name__)

app.config['MYSQL_HOST'] = '127.0.0.1'
app.config['MYSQL_PORT'] = 3308
app.config['MYSQL_USER'] = 'mnix1' # Flashline username
app.config['MYSQL_PASSWORD'] = 'GQ3oe9ph' #phpMyAdmin password
app.config['MYSQL_DB'] = 'Flashline' # Flasjline Username
    
mysql = MySQL(app) 

@app.route('/test-connection')
def test_connection():
    try: 
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        return "Connected to database"
    except Exception as e:
        return f"Not Connected: {e}"


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/hello')
def hello():
    return 'Hello message'

@app.route('/hellothere')
def hellothere():
    name =  "General Kenobi"
    return render_template("hellothere.html", values=name)


@app.route('/values')
def values():
    myInteger = 3
    return render_template('values.html', value = myInteger)

@app.route('/pokedex')
def loop():
    pokedex = ["Pikachu", "Charizard", "Squirtle", "Jigglypuff",  
           "Bulbasaur", "Gengar", "Charmander", "Mew", "Lugia", "Gyarados"]     
    return render_template('pokedex.html', pokedex = pokedex)
       
@app.route('/faculty')
def displayFaculty():
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * from instructor")
        mysql.connection.commit()
        data = cursor.fetchall()
        cursor.close()
        print(data)
        #return f"Done!! Query Result is {data}"
        return render_template('faculty.html', data=data)

@app.route('/submit-grade', methods=['GET', 'POST'])
def submitGrade():
    error = None
    success = None
    form_data = {
        'student_id': '',
        'course_id': '',
        'section_id': '',
        'semester': '',
        'year': '',
        'grade': '',
        'action': '',
    }

    if request.method == 'POST':
        form_data = {
            key: request.form.get(key, '').strip()
            for key in form_data
        }

        if not all(form_data.values()):
            error = 'Complete every field before submitting or changing a grade.'
        elif not form_data['student_id'].isdecimal():
            error = 'Student ID must be a positive whole number.'
        elif not form_data['year'].isdecimal():
            error = 'Year must be a whole number.'
        elif form_data['semester'] not in ('Spring', 'Fall', 'Summer'):
            error = 'Choose a valid semester.'
        elif form_data['action'] not in ('submit', 'change'):
            error = 'Choose whether to submit a new grade or change an existing grade.'
        elif len(form_data['course_id']) > 20 or len(form_data['section_id']) > 20:
            error = 'Course ID and section ID must be 20 characters or fewer.'
        elif len(form_data['grade']) > 5:
            error = 'Grade must be 5 characters or fewer.'
        else:
            student_id = int(form_data['student_id'])
            year = int(form_data['year'])

            if student_id > 2147483647:
                error = 'Student ID is outside the supported range.'
            elif year < 1 or year > 65535:
                error = 'Year must be between 1 and 65535.'
            else:
                cursor = mysql.connection.cursor()
                try:
                    cursor.execute(
                        """SELECT grade FROM takes
                        WHERE student_id = %s AND course_id = %s AND sec_id = %s
                        AND semester = %s AND year = %s
                        LIMIT 1 FOR UPDATE""",
                        (
                            student_id,
                            form_data['course_id'],
                            form_data['section_id'],
                            form_data['semester'],
                            year,
                        ),
                    )
                    enrollment = cursor.fetchone()
                    if enrollment is None:
                        error = 'No matching student enrollment was found for that section and semester.'
                    elif form_data['action'] == 'submit' and enrollment[0] not in (None, ''):
                        error = 'This enrollment already has a grade. Choose Change Existing Grade instead.'
                    elif form_data['action'] == 'change' and enrollment[0] in (None, ''):
                        error = 'This enrollment does not have a grade to change. Choose Submit New Grade instead.'
                    if error:
                        mysql.connection.rollback()
                    else:
                        cursor.callproc(
                            'give_grade',
                            (
                                str(student_id),
                                form_data['course_id'],
                                form_data['section_id'],
                                form_data['semester'],
                                year,
                                form_data['grade'],
                            ),
                        )
                        mysql.connection.commit()
                        success = (
                            'Grade changed successfully.'
                            if form_data['action'] == 'change'
                            else 'Grade submitted successfully.'
                        )
                except MySQLError:
                    mysql.connection.rollback()
                    app.logger.exception('Failed to submit grade with give_grade procedure')
                    error = 'The database could not submit the grade. Please try again or contact the administrator.'
                finally:
                    cursor.close()

    return render_template(
        'submit_grade.html',
        error=error,
        success=success,
        form_data=form_data,
    )

@app.route('/student')
def displayStudent():
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * from student")
        data = cursor.fetchall()
        cursor.close()
        print(data)
        #return f"Done!! Query Result is {data}"
        return render_template('student.html', data=data)
        

@app.route('/studentSearch', methods=['GET', 'POST'])
def studentSearch():
    data = None
    myName = ''
    myId = ''

    if request.method == 'POST':
        myName = request.form.get('q', '').strip()
        myId = request.form.get('id', '').strip()
        cursor = mysql.connection.cursor()

        if myName and myId:
            cursor.execute(
                "SELECT * FROM student WHERE (first_name LIKE %s OR last_name LIKE %s) AND student_id = %s",
                (f"%{myName}%", myId)
            )
            data = cursor.fetchall()
        elif myName:
            cursor.execute(
                "SELECT * FROM student WHERE student_id LIKE %s",
                (f"%{myName}%",)
            )
            data = cursor.fetchall()
        elif myId:
            cursor.execute(
                "SELECT * FROM student WHERE student_id LIKE %s",
                (f"%{myId}%",)
            )
            data = cursor.fetchall()

        cursor.close()
        print("Results:", data)

    return render_template('studentSearch.html', data=data, myName=myName, myId=myId)



@app.route('/newStudent', methods=['GET', 'POST'])
def newStudent():
    cursor = mysql.connection.cursor()
    error = None

    if request.method == 'POST':
        student_id = request.form.get('student_id', '').strip()
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        account_balance = request.form.get('account_balance', '').strip()
        email = request.form.get('email', '').strip()
        class_year = request.form.get('class_year', '').strip()
        level = request.form.get('level', '').strip()
        program_id = request.form.get('program_id', '').strip()
        advisor_id = request.form.get('advisor_id', '').strip() or None
        dept_name = request.form.get('dept_name', '').strip() or None

        cursor.execute("SELECT student_id FROM student WHERE student_id = %s", (student_id,))
        if cursor.fetchone():
            error = f"Student ID {student_id} already exists."
        else:
            cursor.execute(
                "INSERT INTO student (student_id, first_name, last_name, account_balance, email, class_year, level, program_id, advisor_id, dept_name) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (student_id, first_name, last_name, account_balance, email, class_year, level, program_id, advisor_id, dept_name)
            )
            mysql.connection.commit()
            
    cursor.execute("SELECT dept_name FROM department ORDER BY dept_name")
    departments = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT * FROM student")
    data = cursor.fetchall()
    cursor.close()

    return render_template('newStudent.html', departments=departments, data=data, error=error)


        
@app.route('/facultysearch',  methods = ['GET','POST'])
def facultySearch():

        if request.method == 'GET':
            return render_template('facultysearch.html')
        if request.method == 'POST':
            myName = request.form['name']
            myId = request.form['id']
            print(myName, myId)    
            if myId != "()":
                cursor = mysql.connection.cursor()
                cursor.execute("SELECT * from instructor where name = %s",[myName])
                mysql.connection.commit()
                data = cursor.fetchall()
                cursor.close()
            elif myName != "()":
                cursor = mysql.connection.cursor()
                cursor.execute("SELECT * from instructor where id = %s",[myId])
                mysql.connection.commit()
                data = cursor.fetchall()
                cursor.close()
            
            else:
                 return render_template('facultysearch.html')
            
            print(data)
            #return f"Done!! Query Result is {data}"
            return render_template('faculty.html', data=data)

@app.route('/newfaculty', methods=['GET', 'POST'])
def newFaculty():
    cursor = mysql.connection.cursor()

    if request.method == 'POST':
        id = request.form.get('instructor_id', '').strip()
        fname = request.form.get('first_name', '').strip()
        mname = request.form.get('middle_name', '').strip() or None
        lname = request.form.get('last_name', '').strip()
        myDept = request.form.get('dept_name', '').strip()
        mySalary = request.form.get('salary', '').strip()
        e = request.form.get('email', '').strip()
        street = request.form.get('street', '').strip() or None
        apt = request.form.get('apartment', '').strip() or None
        zip_code = request.form.get('zip_code', '').strip() or None
        dob = request.form.get('date_of_birth', '').strip() or None

        cursor.execute(
            """INSERT INTO instructor 
            (instructor_id, first_name, middle_name, last_name, dept_name, salary, email, street, apartment, zip_code, date_of_birth) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            [id, fname, mname, lname, myDept, mySalary, e, street, apt, zip_code, dob]
        )
        mysql.connection.commit()

        cursor.execute("SELECT * FROM instructor")
        data = cursor.fetchall()
        cursor.close()
        return render_template('faculty.html', data=data)

    cursor.execute("SELECT dept_name FROM Department ORDER BY dept_name")
    departments = [row[0] for row in cursor.fetchall()]
    cursor.close()
    return render_template('newfaculty.html', departments=departments)
@app.route('/department')
def displayDepartment():
    cursor = mysql.connection.cursor()
    cursor.execute("CALL read_department()")
    data = cursor.fetchall()
    cursor.close()
    return render_template('department.html', data=data)


@app.route('/newdepartment', methods=['POST'])
def newDepartment():
    dname = request.form['dept_name']
    building = request.form['building']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL create_department(%s, %s)", [dname, building])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM department")
    data = cursor.fetchall()
    cursor.close()
    return render_template('department.html', data=data)


@app.route('/updatedepartment', methods=['POST'])
def updateDepartment():
    dname = request.form['dept_name']
    building = request.form['building']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL update_department(%s, %s)", [dname, building])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM department")
    data = cursor.fetchall()
    cursor.close()
    return render_template('department.html', data=data)


@app.route('/deletedepartment', methods=['POST'])
def deleteDepartment():
    dname = request.form['dept_name']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL delete_department(%s)", [dname])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM department")
    data = cursor.fetchall()
    cursor.close()
    return render_template('department.html', data=data)

@app.route('/classroom')
def displayClassroom():
    cursor = mysql.connection.cursor()
    cursor.execute("CALL read_classroom()")
    data = cursor.fetchall()
    cursor.close()
    return render_template('classroom.html', data=data)


@app.route('/newclassroom', methods=['POST'])
def newClassroom():
    building = request.form['building']
    room = request.form['room_number']
    capacity = request.form['capacity']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL create_classroom(%s, %s, %s)", [building, room, capacity])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM classroom")
    data = cursor.fetchall()
    cursor.close()
    return render_template('classroom.html', data=data)


@app.route('/updateclassroom', methods=['POST'])
def updateClassroom():
    building = request.form['building']
    room = request.form['room_number']
    capacity = request.form['capacity']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL update_classroom(%s, %s, %s)", [building, room, capacity])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM classroom")
    data = cursor.fetchall()
    cursor.close()
    return render_template('classroom.html', data=data)


@app.route('/deleteclassroom', methods=['POST'])
def deleteClassroom():
    building = request.form['building']
    room = request.form['room_number']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL delete_classroom(%s, %s)", [building, room])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM classroom")
    data = cursor.fetchall()
    cursor.close()
    return render_template('classroom.html', data=data)

@app.route('/course')
def displayCourse():
    cursor = mysql.connection.cursor()
    cursor.execute("CALL read_course()")
    data = cursor.fetchall()
    cursor.close()
    return render_template('course.html', data=data)


@app.route('/newcourse', methods=['POST'])
def newCourse():
    crn = request.form['CRN']
    title = request.form['title']
    dname = request.form['dept_name']
    credits = request.form['credits']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL create_course(%s, %s, %s, %s)", [crn, title, dname, credits])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM course")
    data = cursor.fetchall()
    cursor.close()
    return render_template('course.html', data=data)


@app.route('/updatecourse', methods=['POST'])
def updateCourse():
    crn = request.form['CRN']
    title = request.form['title']
    dname = request.form['dept_name']
    credits = request.form['credits']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL update_course(%s, %s, %s, %s)", [crn, title, dname, credits])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM course")
    data = cursor.fetchall()
    cursor.close()
    return render_template('course.html', data=data)


@app.route('/deletecourse', methods=['POST'])
def deleteCourse():
    crn = request.form['CRN']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL delete_course(%s)", [crn])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM course")
    data = cursor.fetchall()
    cursor.close()
    return render_template('course.html', data=data)

@app.route('/timeslot')
def displayTimeSlot():
    cursor = mysql.connection.cursor()
    cursor.execute("CALL read_time_slot()")
    data = cursor.fetchall()
    cursor.close()
    return render_template('time_slot.html', data=data)


@app.route('/newtimeslot', methods=['POST'])
def newTimeSlot():
    tid = request.form['time_slot_id']
    day = request.form['day']
    shr = request.form['start_hr']
    smin = request.form['start_min']
    ehr = request.form['end_hr']
    emin = request.form['end_min']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL create_time_slot(%s, %s, %s, %s, %s, %s)", [tid, day, shr, smin, ehr, emin])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM time_slot")
    data = cursor.fetchall()
    cursor.close()
    return render_template('time_slot.html', data=data)


@app.route('/updatetimeslot', methods=['POST'])
def updateTimeSlot():
    tid = request.form['time_slot_id']
    day = request.form['day']
    shr = request.form['start_hr']
    smin = request.form['start_min']
    ehr = request.form['end_hr']
    emin = request.form['end_min']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL update_time_slot(%s, %s, %s, %s, %s, %s)", [tid, day, shr, smin, ehr, emin])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM time_slot")
    data = cursor.fetchall()
    cursor.close()
    return render_template('time_slot.html', data=data)


@app.route('/deletetimeslot', methods=['POST'])
def deleteTimeSlot():
    tid = request.form['time_slot_id']
    day = request.form['day']
    shr = request.form['start_hr']
    smin = request.form['start_min']

    cursor = mysql.connection.cursor()
    cursor.execute("CALL delete_time_slot(%s, %s, %s, %s)", [tid, day, shr, smin])
    mysql.connection.commit()

    cursor.execute("SELECT * FROM time_slot")
    data = cursor.fetchall()
    cursor.close()
    return render_template('time_slot.html', data=data)

if __name__ == "__main__":
    app.run(debug=True, port=5050)


