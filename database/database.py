import sqlite3 # Import SQLite
from models.food import Food
from models.food_entry import FoodEntry
from models.meal import Meal
from models.day import Day
from models.workout import Workout
from models.exercise import Exercise
from models.cardio_session import CardioSession
from datetime import date

# Create a connection for each thread
def get_connection():
    connection = sqlite3.connect("kinetiq.db") # Connect SQLite to the database
    connection.execute("PRAGMA foreign_keys = ON") # Enable foreign keys
    return connection


def initialize_database():
    connection = get_connection()
    # Create the foods table with values (columns) if it doesn't exist already
    connection.execute("""
        CREATE TABLE IF NOT EXISTS foods (
            id INTEGER PRIMARY KEY,
            fdc_id TEXT,
            name TEXT NOT NULL,
            kcal REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL    
        )
    """)

    # Create the meals table 
    connection.execute("""
        CREATE TABLE IF NOT EXISTS meals (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL    
        )
    """)

    # Create the meal_foods table 
    connection.execute("""
        CREATE TABLE IF NOT EXISTS meal_foods (
            id INTEGER PRIMARY KEY,
            meal_id INTEGER NOT NULL,
            food_id INTEGER NOT NULL,
            quantity REAL NOT NULL,
            FOREIGN KEY (meal_id) REFERENCES meals(id),   
            FOREIGN KEY (food_id) REFERENCES foods(id)   
        )
    """)

    # Create the days table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS days (
            id INTEGER PRIMARY KEY,
            date TEXT NOT NULL UNIQUE
        )
    """)

    # Create the day_meals table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS day_meals (
            day_id INTEGER NOT NULL,
            meal_id INTEGER NOT NULL,
            FOREIGN KEY (meal_id) REFERENCES meals(id),
            FOREIGN KEY (day_id) REFERENCES days(id)
        )
    """)

    # Create the workouts table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            elapsed_seconds REAL NOT NULL DEFAULT 0,
            started_at REAL,
            is_running INTEGER NOT NULL DEFAULT 0,
            is_completed INTEGER NOT NULL DEFAULT 0
        )
    """)

    # Create the exercises table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS exercises (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            workout_id INTEGER NOT NULL,
            FOREIGN KEY (workout_id) REFERENCES workouts(id) ON DELETE CASCADE
        )
    """)

    # Create the sets table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS sets (
            id INTEGER PRIMARY KEY,
            exercise_id INTEGER NOT NULL,
            reps INTEGER NOT NULL,
            weight REAL NOT NULL,
            FOREIGN KEY (exercise_id) REFERENCES exercises(id) ON DELETE CASCADE
        )
    """)

    # Create the day_workouts table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS day_workouts (
            day_id INTEGER NOT NULL,
            workout_id INTEGER NOT NULL,
            FOREIGN KEY (day_id) REFERENCES days(id),
            FOREIGN KEY (workout_id) REFERENCES workouts(id)
        )
    """)

    # Create the cardio_sessions table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS cardio_sessions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            distance REAL,
            duration REAL NOT NULL
        )
    """)

    # Create the day_cardio table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS day_cardio (
            day_id INTEGER NOT NULL,
            cardio_id INTEGER NOT NULL,
            FOREIGN KEY (day_id) REFERENCES days(id),
            FOREIGN KEY (cardio_id) REFERENCES cardio_sessions(id)
        )
    """)

    # Saved workout routines
    connection.execute("""
        CREATE TABLE IF NOT EXISTS workout_templates (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        )
    """)

    # Exercises belonging to a saved routine
    connection.execute("""
        CREATE TABLE IF NOT EXISTS template_exercises (
            id INTEGER PRIMARY KEY,
            template_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            position INTEGER NOT NULL,
            set_count INTEGER NOT NULL DEFAULT 3,
            FOREIGN KEY (template_id)
                REFERENCES workout_templates(id)
                ON DELETE CASCADE,
            UNIQUE (template_id, position)
        )
    """)

    # Default set values for a template
    connection.execute("""
        CREATE TABLE IF NOT EXISTS template_sets (
            id INTEGER PRIMARY KEY,
            template_exercise_id INTEGER NOT NULL,
            set_number INTEGER NOT NULL,
            reps INTEGER,
            weight REAL,
            FOREIGN KEY (template_exercise_id)
                REFERENCES template_exercises(id)
                ON DELETE CASCADE,
            UNIQUE (template_exercise_id, set_number)
        )
    """)

    connection.commit()
    connection.close()

initialize_database()

# Save a food object into the foods database
def save_food(food):
    connection = get_connection()

    try:
        # Check whether this USDA food is already saved.
        if food.fdc_id is not None:
            cursor = connection.execute("""
                SELECT id
                FROM foods
                WHERE fdc_id = ?
            """, (str(food.fdc_id),))

            row = cursor.fetchone()

            if row:
                food.id = row[0]
                return food.id

        # Save a new food if it doesn't already exist.
        cursor = connection.execute("""
            INSERT INTO foods (
                fdc_id, name, kcal, protein, carbs, fat
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            str(food.fdc_id) if food.fdc_id is not None else None,
            food.name,
            food.kcal,
            food.pro,
            food.carb,
            food.fat
        ))

        food.id = cursor.lastrowid
        connection.commit()

        return food.id

    finally:
        connection.close()

# Load foods from the database
def get_foods():
    connection = get_connection()

    cursor = connection.execute("""
        SELECT id, fdc_id, name, kcal, protein, carbs, fat
        FROM foods
    """)

    rows = cursor.fetchall()

    foods = []

    for row in rows:
        food = Food(
            name=row[2],
            kcal=row[3],
            pro=row[4],
            carb=row[5],
            fat=row[6],
            id=row[0],
            fdc_id=row[1]
        )

        foods.append(food)

    connection.close()
    return foods

# Save meals to the table
def save_meal(meal, day_id=None):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO meals (name)
        VALUES (?)
    """, (meal.name,))

    meal_id = cursor.lastrowid
    meal.id = meal_id

    for entry in meal.entries:
        connection.execute("""
            INSERT INTO meal_foods (meal_id, food_id, quantity)
            VALUES(?,?,?)
        """, (meal_id, entry.food.id, entry.quantity))

    if day_id is not None:
        connection.execute("""
            INSERT INTO day_meals (day_id, meal_id)
            VALUES (?, ?)
        """, (day_id, meal_id))


    connection.commit()
    connection.close()

    return meal_id

# Load a meal at meal_id
def get_meal(connection, meal_id):

    cursor = connection.execute("""
        SELECT name
        FROM meals
        WHERE id = ?
    """, (meal_id,))

    row = cursor.fetchone()
    meal = Meal(row[0], meal_id)

    cursor = connection.execute("""
            SELECT id, food_id, quantity
            FROM meal_foods
            WHERE meal_id = ?
        """, (meal_id,))

    row = cursor.fetchall()

    for food_entry in row:
        entry_id = food_entry[0]
        food_id = food_entry[1]
        quantity = food_entry[2]

        food = get_food(connection, food_id)

        meal.add_food(food, quantity, entry_id)
        
    return meal

# Save days into the date table, return the ID of the day
def save_day(day):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO days (date)
        VALUES (?)
    """, (day.date,))

    day_id = cursor.lastrowid

    for meal in day.meals:

        if meal.id is None:
            cursor = connection.execute("""
                INSERT INTO meals (name)
                VALUES (?)
            """, (meal.name,))

            meal.id = cursor.lastrowid

        connection.execute("""
            INSERT INTO day_meals (day_id, meal_id)
            VALUES (?, ?)
        """, (day_id, meal.id))

    for workout in day.workouts:
        workout_id = save_workout(workout)

        connection.execute("""
            INSERT INTO day_workouts
            VALUES (?,?)
        """, (day_id, workout_id))

    for cardio in day.cardio_sessions:
        cardio_id = save_cardio(cardio)

        connection.execute("""
            INSERT INTO day_cardio
            VALUES (?,?)
        """, (day_id, cardio_id))

    connection.commit()
    connection.close()
    return day_id

# Load a day at day_id
def get_day(connection, day_id):
    
    cursor = connection.execute("""
        SELECT date
        FROM days
        WHERE id = ?
    """, (day_id,))

    row = cursor.fetchone()
    
    if row is None:
        raise ValueError(f"No day found with ID {day_id}")

    day_date = date.fromisoformat(row[0])
    day = Day(day_date, day_id)

    cursor = connection.execute("""
        SELECT meal_id 
        FROM day_meals
        WHERE day_id = ?
    """, (day_id,))

    rows = cursor.fetchall()
    for row in rows:
        meal_id = row[0]
        meal = get_meal(connection, meal_id)
        day.add_meal(meal)

    cursor = connection.execute("""
        SELECT workout_id
        FROM day_workouts
        WHERE day_id = ?
    """, (day_id,))

    rows = cursor.fetchall()
    for row in rows:
        workout_id = row[0]
        workout = get_workout(connection, workout_id)
        day.add_workout(workout)

    cursor = connection.execute("""
        SELECT cardio_id
        FROM day_cardio
        WHERE day_id = ?
    """, (day_id,))

    rows = cursor.fetchall()
    for row in rows:
        cardio_id = row[0]
        cardio_session = get_cardio(connection, cardio_id)
        day.add_cardio(cardio_session)

    return day

# Save workouts to workouts table
def save_workout(workout):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO workouts (name)
        VALUES (?)
    """, (workout.name,))

    workout_id = cursor.lastrowid

    for exercise in workout.exercises:
        cursor = connection.execute("""
            INSERT INTO exercises (name, workout_id)
            VALUES (?, ?)
        """, (exercise.name, workout_id))

        exercise_id = cursor.lastrowid
        for current_set in exercise.sets:
            reps = current_set[1]
            weight = current_set[2]
            connection.execute("""
                INSERT INTO sets (exercise_id, reps, weight)
                VALUES (?, ?, ?)
            """, (exercise_id, reps, weight))

    connection.commit()
    connection.close()
    return workout_id

# Load a workout at workout_id
def get_workout(connection, workout_id):

    cursor = connection.execute("""
        SELECT id, name, is_completed 
        FROM workouts
        WHERE id = ?
    """, (workout_id,))

    row = cursor.fetchone()

    if row is None:
        return None

    workout = Workout(row[1], row[0], row[2])

    cursor = connection.execute("""
        SELECT id, name
        FROM exercises
        WHERE workout_id = ?
    """, (workout_id,))

    rows = cursor.fetchall()
    for row in rows:
        exercise_id = row[0]
        exercise = Exercise(row[1], row[0])

        cursor = connection.execute("""
            SELECT id, reps, weight
            FROM sets
            WHERE exercise_id = ?
            ORDER BY id
        """, (exercise_id,))

        set_rows = cursor.fetchall()

        for set_row in set_rows:
            set_id = set_row[0]
            reps = set_row[1]
            weight = set_row[2]
            exercise.add_set(reps, weight, set_id)

        workout.add_exercise(exercise)

    return workout

# Save a cardio session
def save_cardio(cardio):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO cardio_sessions (name, distance, duration)
        VALUES (?, ?, ?)
    """, (cardio.name, cardio.distance, cardio.duration))

    cardio_id = cursor.lastrowid

    connection.commit()
    connection.close()
    return cardio_id

# Load a cardio session
def get_cardio(connection, cardio_id):
    cursor = connection.execute("""
        SELECT name, distance, duration
        FROM cardio_sessions
        WHERE id = ?
    """, (cardio_id,))

    row = cursor.fetchone()

    if row is None:
        return None

    cardio_session = CardioSession(
        row[0], row[1], row[2], cardio_id
    )

    return cardio_session

# Return all days in descending order
def get_days():
    connection = get_connection()

    cursor = connection.execute("""
        SELECT id, date
        FROM days
        ORDER BY date DESC
    """)

    rows = cursor.fetchall()
    connection.close()

    return rows

# Return food at food_id
def get_food(connection, food_id):
    cursor = connection.execute("""
        SELECT id, fdc_id, name, kcal, protein, carbs, fat
        FROM foods
        WHERE id = ?
    """, (food_id,))

    row = cursor.fetchone()

    return Food(name=row[2],
        kcal=row[3],
        pro=row[4],
        carb=row[5],
        fat=row[6],
        id=row[0],
        fdc_id=row[1]
    )

# Add food to preexisting meal
def add_food_to_meal(meal_id, food_id, quantity):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO meal_foods (meal_id, food_id, quantity)
        VALUES (?,?,?)
    """, (meal_id,food_id,quantity))

    connection.commit()
    connection.close()

# Delete a meal from a day
def delete_meal(meal_id):
    connection = get_connection()

    connection.execute("""
        DELETE FROM meal_foods
        WHERE meal_id =?
    """, (meal_id,))

    connection.execute("""
        DELETE FROM day_meals
        WHERE meal_id = ?
    """, (meal_id,))

    connection.execute("""
        DELETE FROM meals
        WHERE id = ?
    """, (meal_id,))

    connection.commit()
    connection.close()

# Delete an existing food_entry
def delete_food_entry(entry_id):
    connection = get_connection()

    connection.execute("""
        DELETE FROM meal_foods
        WHERE id = ?
    """, (entry_id,))

    connection.commit()
    connection.close()

# Modify an exisiting food_entry
def update_food_entry(entry_id, quantity):
    connection = get_connection()

    connection.execute("""
        UPDATE meal_foods
        SET quantity = ?
        WHERE id = ?
    """, (quantity, entry_id))

    connection.commit() 
    connection.close()

# Return a day object at day_date
def get_day_by_date(day_date):
    connection = get_connection()

    cursor = connection.execute("""
        SELECT id
        FROM days
        WHERE date = ?
    """, (day_date,))

    row = cursor.fetchone()
    connection.close()

    return row[0] if row else None

# Returns day at day_date or creates one if none exists
def get_or_create_day(day_date):
    connection = get_connection()

    cursor = connection.execute("""
        SELECT id
        FROM days
        WHERE date = ?
    """, (day_date,))

    row = cursor.fetchone()

    if row:
        connection.close()
        return row[0]

    cursor = connection.execute("""
        INSERT INTO days (date)
        VALUES (?)
    """, (day_date,))

    day_id = cursor.lastrowid

    # Create the default meals
    default_meals = ["Breakfast", "Lunch", "Dinner", "Snacks"]

    for meal_name in default_meals:

        cursor = connection.execute("""
            INSERT INTO meals (name)
            VALUES (?)
        """, (meal_name,))

        meal_id = cursor.lastrowid

        connection.execute("""
            INSERT INTO day_meals (day_id, meal_id)
            VALUES (?, ?)
        """, (day_id, meal_id))

    connection.commit()
    connection.close()

    return day_id

# Save a workoutout template
def save_workout_template(workout):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO workout_templates (name)
            VALUES (?)
        """, (workout.name,))

        template_id = cursor.lastrowid

        for position, exercise in enumerate(workout.exercises):
            cursor = connection.execute("""
                INSERT INTO template_exercises (
                    template_id, name, position, set_count
                    )
                    VALUES (?,?,?,?)
                    """, (
                        template_id,
                        exercise.name,
                        position,
                        max(len(exercise.sets), 3)
                    ))

            template_exercise_id = cursor.lastrowid

            for set_number, current_set in enumerate(exercise.sets, start=1):
                set_id, reps, weight = current_set

                connection.execute("""
                    INSERT INTO template_sets (
                        template_exercise_id,
                        set_number,
                        reps,
                        weight
                    )
                    VALUES (?,?,?,?)
                """, (
                    template_exercise_id,
                    set_number,
                    reps,
                    weight
                ))

        connection.commit()
        return template_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# Return the template for a workout
def get_workout_templates(connection):
    cursor = connection.execute("""
        SELECT id, name
        FROM workout_templates
        ORDER BY name
    """)

    return cursor.fetchall()

# Return all of the information from a workout_template
def get_workout_template(connection, template_id):
    cursor = connection.execute("""
        SELECT id, name
        FROM workout_templates
        WHERE id = ?
    """, (template_id,))

    row = cursor.fetchone()

    if row is None:
        return None

    template_id, name = row
    workout = Workout(name)

    cursor = connection.execute("""
        SELECT id, name, set_count
        FROM template_exercises
        WHERE template_id = ?
        ORDER BY position
    """, (template_id,))

    for exercise_id, exercise_name, set_count in cursor.fetchall():
        exercise = Exercise(exercise_name)

        cursor = connection.execute("""
            SELECT reps, weight
            FROM template_sets
            WHERE template_exercise_id = ?
            ORDER BY set_number
        """, (exercise_id,))

        for reps, weight in cursor.fetchall():
            exercise.add_set(reps, weight)

        # If no starting sets were saved, create empty set slots.
        if not exercise.sets:
            exercise.sets = [(0, 0.0)] * set_count

        workout.add_exercise(exercise)

    return workout

# Add a new set to an existing exercise
def add_set_to_exercise(connection, exercise_id):

    cursor = connection.execute("""
        SELECT reps, weight
        FROM sets
        WHERE exercise_id = ?
        ORDER BY id DESC
        LIMIT 1
    """, (exercise_id,))

    last_set = cursor.fetchone()

    if last_set is None:
        reps, weight = 0, 0.0
    else:
        reps, weight = last_set

    connection.execute("""
        INSERT INTO sets (exercise_id, reps, weight)
        VALUES (?,?,?)
    """, (exercise_id, reps, weight))

    connection.commit()

# Delete a set from an exercise
def delete_set(connection, set_id, exercise_id):
    connection.execute("""
        DELETE FROM sets
        WHERE id = ?
        AND exercise_id = ?
    """, (set_id, exercise_id))

    connection.commit()

# Add an exercise to a workout
def add_exercise_to_workout(connection, workout_id, exercise_name):
    cursor = connection.execute("""
        INSERT INTO exercises (name, workout_id)
        VALUES (?, ?)
    """, (exercise_name, workout_id))

    connection.commit()

    return cursor.lastrowid

# Delete an existing exercise
def delete_exercise(connection, exercise_id):
    connection.execute("""
        DELETE FROM exercises
        WHERE id = ? 
    """, (exercise_id,))

    connection.commit()