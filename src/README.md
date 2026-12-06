# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teacher login required to sign up or unregister students

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

4. Create a teacher account in another terminal. The password is prompted
   securely and is stored as a salted PBKDF2 hash in a local, git-ignored file:

   ```
   python src/create_teacher.py teacher
   ```

5. In the activity page, select **Teacher login** and sign in with that account.
   Visitors can still view activities and participants, but only signed-in
   teachers can register or unregister students.

For stable sessions across server restarts, set a private `SESSION_SECRET`
environment variable before starting the app. If it is omitted, the app uses a
random secret for the current process, so existing sessions expire when it
restarts. Do not commit the teacher account file or session secret.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| GET    | `/auth/status`                                                    | Check whether the current browser session is signed in              |
| POST   | `/auth/login`                                                      | Sign in as a teacher                                                 |
| POST   | `/auth/logout`                                                     | Sign out the current teacher                                         |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher login required)                       |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
