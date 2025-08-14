from flask import Flask, render_template, redirect, url_for, request,  flash, get_flashed_messages

from pymongo import MongoClient
from dotenv import load_dotenv
import os

from bson.objectid import ObjectId # Import ObjectId

# Load environment variables from the .env file
load_dotenv() # No argument because by default it is looking for a file named .env

app = Flask(__name__)

# # --- Flask Configuration ---
# The SECRET_KEY is essential for sessions and flash messages
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY')

# Si la clave no está configurada (por ejemplo, en producción), es mejor que el
# programa falle para evitar correr sin seguridad.
if not app.config['SECRET_KEY']:
    raise ValueError("No SECRET_KEY set for Flask application.")

# --- MongoDB Connection Setup ---
# Get the MongoDB URI from the environment variables
mongo_uri = os.getenv("MONGO_URI")

# If the URI is not found, raise an error
if not mongo_uri:
    raise ValueError("MONGO_URI environment variable is not set.")

# Establish the connection to the MongoDB client
client = MongoClient(mongo_uri)

# Select the database and collection
db = client.todolist
tasks_collection = db.tasks

# A simple route to test the connection (optional)
@app.route('/test-db')
def test_db():
    try:
        # The ismaster command is cheap and does not require auth.
        client.admin.command('ismaster')
        return '<h1>Database connection successful!</h1>'
    except Exception as e:
        return f'<h1>Database connection failed: {e}</h1>'

# The main route for our application (we'll build on this)
@app.route('/')
def index():
    # Fetch all documents from the 'tasks' collection
    todos = list(tasks_collection.find())
    # Debug: print(todos)

    # Pass the list of to-dos to our template
    return render_template('index.html', list_todos=todos)


# This is our new route to handle adding a to-do
@app.route('/add_todo', methods=['POST'])
def add_todo():
    # Use the 'request' object to get data from the form
    task_content = request.form.get('task_name')
    employee_name = request.form.get('employee')
    
    # Checkboxes only send a value if they are checked.
    # The key 'is_completed' will exist in request.form if the box was checked,
    # otherwise it will be None.
    is_completed_status = 'is_completed' in request.form

    # Create a new document to insert into the collection
    new_task = {
        'task': task_content,
        'employee': employee_name,
        'completed': is_completed_status
    }

    # Insert the new document into the database
    tasks_collection.insert_one(new_task)
    
    # Add a success flash message
    flash(f'Successfully added task: "{task_content}"')

    # Redirect back to the main page after the form submission
    return redirect(url_for('index'))


# This is our new route to handle marking a to-do as complete
# You'll need to import ObjectId from the bson library to handle MongoDB's IDs correctly.

@app.route('/remove/<task_id>')
def remove_task(task_id):
    # # Use ObjectId to convert the string ID from the URL to a MongoDB ID
    try:
        tasks_collection.delete_one({'_id': ObjectId(task_id)})    
     # Add a success flash message
        flash('Task was successfully deleted.')
    except Exception as e:
        # Add an error flash message if something goes wrong
        flash('An error occurred during deletion.', 'error')
        print(f"Error during deletion: {e}")
    # Redirect back to the main page
    return redirect(url_for('index'))


@app.route('/complete/<task_id>')
def complete_task(task_id):
    # Update the document with the given ID
    tasks_collection.update_one(
        {'_id': ObjectId(task_id)}, # Filter by the to-do's unique ID
        {'$set': {'completed': True}} # Update the 'completed' field to True
    )
    
    # Redirect back to the main page
    return redirect(url_for('index'))


if __name__ == '__main__':
    # Make sure the app runs on a public IP in the local network
    app.run(debug=False)