STUDENT PERFORMANCE PORTAL  -  DJANGO PROJECT  -  RUN GUIDE
===========================================================

WHAT IS IN THIS VERSION
-----------------------
* Django templates:  every page extends dashboard/templates/dashboard/base.html
  and shows data from the database (students, marks, activities, statistics).
* CRUD:
    - Students   (staff only):  /students/  add / view / edit / delete
    - Activities (staff only to change, everyone can read): /activities/
* Authentication:  sign up (/register/), login (/login/), logout (button in the
  navbar - it is a POST request), change password, "forgot password" e-mail flow.
* Profile:  /profile/  and /profile/edit/  - picture upload, phone, date of
  birth, bio and e-mail.  Staff can also upload a photo for any student.
* Validations (server side + browser side):
    - marks and attendance must be 0-100
    - names cannot contain digits, unique e-mail / username / student ID
    - phone: 10-13 digits, birth date cannot be in the future
    - images: JPG / PNG / WebP only, max 2 MB, must be a real image
    - passwords use Django's password validators (min. 8 characters, not common...)
* Pagination: student list (8 per page) and activities (6 per page), with
  search / filter / sort that are remembered when you change page.
* Student-performance improvements:
    - class rank, class average per subject, "difference to class" column
    - personalised insights (strongest / weakest subject, subjects below the pass
      mark, marks needed for the next grade, attendance warning)
    - staff analytics page (/analytics/): class average, pass rate, grade
      distribution, subject averages, top performers, students needing attention
    - student list can be filtered to "Top performers" or "Needs attention"

FIRST-TIME SETUP (Windows PowerShell in VS Code)
------------------------------------------------
1. Extract the ZIP and open the django_project folder in VS Code.
2. python -m venv venv
3. .\venv\Scripts\Activate.ps1
   (if blocked:  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass)
4. python -m pip install -r requirements.txt        (installs Django and Pillow)
5. python manage.py migrate                         <-- IMPORTANT: new migrations
6. python manage.py runserver
7. Open http://127.0.0.1:8000/

The included db.sqlite3 keeps your existing users and students.  Migration 0003
adds the new profile columns and 0004 creates the Activity table with the nine
activities (the six that used to be hard-coded in the page + three new ones).

ACCOUNTS
--------
* Your existing superuser (anliya) is a staff account, so it can manage students
  and activities and see /analytics/.
* Create another with:  python manage.py createsuperuser
* Students register themselves at /register/ and log in at /login/.
* To make an existing user staff: Admin site -> Users -> tick "Staff status".

OPTIONAL: DEMO DATA FOR TRYING OUT PAGINATION
---------------------------------------------
    python manage.py seed_demo --students 25
Creates 25 sample students (no login accounts).  Delete them from /students/ or
the admin site when you no longer need them.

PASSWORD-RESET E-MAILS
----------------------
E-mails are printed in the terminal that runs "runserver" (console backend).
Configure EMAIL_BACKEND in mysite/settings.py to send real e-mails.

UPLOADED FILES
--------------
Pictures are stored in the media/ folder (created automatically) and are served
by Django only while DEBUG = True.

RUN THE TESTS
-------------
    python manage.py test
