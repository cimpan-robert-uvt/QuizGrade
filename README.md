# QuizGrade 🎓

### Description
QuizGrade is a web application I built to make the testing process easier in schools or universities. Its main goal is to help teachers create quizzes quickly and avoid manual grading as much as possible. Also, students can take exams online and see their grades instantly.

---

### Technologies 🛠️
The project uses a simple Model-View-Template architecture. I used standard technologies, such as:

* **Backend:** Python and Django (for the app logic)
* **Database:** SQLite (to store users and quizzes)
* **Frontend:** HTML5, CSS3, and JavaScript (for the interface)

### Design 🎨
I chose a minimalist design with blue and purple shades. These are cool colors that reduce visual stress during tests and help keep the focus on the content.

---

### Implemented Features ✅
Currently, the application supports the complete testing flow:

- [x] **Authentication:** registration and login for teachers and students
- [x] **Roles:** different dashboard depending on the user type
- [x] **Teacher:** can create dynamic quizzes (add as many questions as needed directly from the browser)
- [x] **Student:** sees the list of available quizzes
- [x] **Student:** can take the quiz and receives the grade automatically at the end
- [x] **Validations:** you cannot save a quiz without questions or an answer without marking the correct choice

---

### Running instructions 🚀
To run the project locally, you need Python 3.10. Open a terminal in the project folder (where `manage.py` is located) and run the following commands:

1. Install necessary libraries:
```bash
pip install django
```
2. Configure the database:
```bash
python manage.py migrate
```
3. Start the server:
```bash
python manage.py runserver
```

Now you can open the browser at:
```bash
http://127.0.0.1:8000/
```
