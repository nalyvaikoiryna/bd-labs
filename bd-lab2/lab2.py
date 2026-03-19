import time
import threading
import psycopg2
import os

# Database connection settings from environment variables
DB_CONFIG = {
    "host": os.getenv("PGHOST", "localhost"),
    "port": int(os.getenv("PGPORT", "5432")),
    "dbname": os.getenv("PGDATABASE", "postgres"),
    "user": os.getenv("PGUSER", "postgres"),
    "password": os.getenv("PGPASSWORD", "postgres"),
}

# Number of concurrent threads
THREADS = 10

# Number of increments per thread
ITERATIONS = 10_000

# Target row ID
USER_ID = 1


def get_connection():
    # Create a new database connection
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    return conn


def init_db():
    # Create table if it does not exist
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_counter (
            user_id INT PRIMARY KEY,
            counter INT NOT NULL,
            version INT NOT NULL
        )
    """)

    # Insert initial row or reset existing one
    cur.execute("""
        INSERT INTO user_counter (user_id, counter, version)
        VALUES (%s, 0, 0)
        ON CONFLICT (user_id)
        DO UPDATE SET counter = 0, version = 0
    """, (USER_ID,))

    conn.commit()
    cur.close()
    conn.close()


def reset_counter():
    # Reset counter and version before each test
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE user_counter
        SET counter = 0, version = 0
        WHERE user_id = %s
    """, (USER_ID,))

    conn.commit()
    cur.close()
    conn.close()


def get_final_state():
    # Read final counter and version values
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT counter, version FROM user_counter WHERE user_id = %s",
        (USER_ID,)
    )
    result = cur.fetchone()

    cur.close()
    conn.close()
    return result


# 1. Lost Update
def worker_lost_update():
    conn = get_connection()
    cur = conn.cursor()

    for _ in range(ITERATIONS):
        # Read current counter value
        cur.execute("SELECT counter FROM user_counter WHERE user_id = %s", (USER_ID,))
        counter = cur.fetchone()[0]

        # Increment in application code
        counter += 1

        # Write updated value back
        cur.execute(
            "UPDATE user_counter SET counter = %s WHERE user_id = %s",
            (counter, USER_ID)
        )

        # Commit each update as a separate transaction
        conn.commit()

    cur.close()
    conn.close()


# 2. In-place Update
def worker_in_place():
    conn = get_connection()
    cur = conn.cursor()

    for _ in range(ITERATIONS):
        # Increment directly in SQL
        cur.execute(
            "UPDATE user_counter SET counter = counter + 1 WHERE user_id = %s",
            (USER_ID,)
        )

        # Commit each update
        conn.commit()

    cur.close()
    conn.close()


# 3. Row-level Locking
def worker_for_update():
    conn = get_connection()
    cur = conn.cursor()

    for _ in range(ITERATIONS):
        # Lock the row for update
        cur.execute(
            "SELECT counter FROM user_counter WHERE user_id = %s FOR UPDATE",
            (USER_ID,)
        )
        counter = cur.fetchone()[0]

        # Increment in application code
        counter += 1

        # Update row with new value
        cur.execute(
            "UPDATE user_counter SET counter = %s WHERE user_id = %s",
            (counter, USER_ID)
        )

        # Commit and release the lock
        conn.commit()

    cur.close()
    conn.close()


# 4. Optimistic Concurrency Control
def worker_optimistic():
    conn = get_connection()
    cur = conn.cursor()

    for _ in range(ITERATIONS):
        while True:
            # Read current counter and version
            cur.execute(
                "SELECT counter, version FROM user_counter WHERE user_id = %s",
                (USER_ID,)
            )
            counter, version = cur.fetchone()

            # Calculate new values
            new_counter = counter + 1
            new_version = version + 1

            # Update only if version has not changed
            cur.execute("""
                UPDATE user_counter
                SET counter = %s, version = %s
                WHERE user_id = %s AND version = %s
            """, (new_counter, new_version, USER_ID, version))

            # Success: one row was updated
            if cur.rowcount > 0:
                conn.commit()
                break
            else:
                # Conflict detected: rollback and retry
                conn.rollback()

    cur.close()
    conn.close()


def run_test(name, worker_func):
    # Reset row before test
    reset_counter()

    threads = []
    start = time.perf_counter()

    # Start all threads
    for _ in range(THREADS):
        t = threading.Thread(target=worker_func)
        t.start()
        threads.append(t)

    # Wait for all threads to finish
    for t in threads:
        t.join()

    end = time.perf_counter()
    counter, version = get_final_state()

    # Print test results
    print(f"\n=== {name} ===")
    print(f"Time: {end - start:.4f} sec")
    print(f"Final counter: {counter}")
    print(f"Final version: {version}")


if __name__ == "__main__":
    # Initialize database and test row
    init_db()

    # Run all concurrency scenarios
    run_test("1. Lost Update", worker_lost_update)
    run_test("2. In-place Update", worker_in_place)
    run_test("3. Row-level Locking", worker_for_update)
    run_test("4. Optimistic Concurrency Control", worker_optimistic)