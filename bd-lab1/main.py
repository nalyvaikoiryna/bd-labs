from tree import BPlusTree, rebuild_tree
from hash import encode_name
from config import conn


def db_insert_person(conn, full_name: str, phone: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO people(full_name, phone)
            VALUES (%s, %s)
            ON CONFLICT (full_name, phone) DO NOTHING
            RETURNING id
            """,
            (full_name, phone)
        )
        row = cur.fetchone()
        if row:
            return row[0]  # inserted new row, got its id

        # row already existed (conflict), so fetch existing id
        cur.execute(
            "SELECT id FROM people WHERE full_name=%s AND phone=%s",
            (full_name, phone)
        )
        return cur.fetchone()[0]


def db_get_person(conn, pid: int):
    with conn.cursor() as cur:
        cur.execute("SELECT id, full_name, phone FROM people WHERE id=%s", (pid,))
        return cur.fetchone()  # (id, full_name, phone) or None


def db_delete_person(conn, pid: int) -> None:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM people WHERE id=%s", (pid,))


def print_rows(rows):
    if not rows:
        print("not found")
        return
    for r in rows:
        if r:
            print(r[0], r[1], r[2])


def main():
    tree = BPlusTree()

    # Build the in-memory B+tree index from the DB table
    with conn.cursor() as cur:
        cur.execute("SELECT id, full_name FROM people")
        for pid, full_name in cur.fetchall():
            tree.insert(encode_name(full_name), pid)

    while True:
        print("\n1) search  2) range >  3) range <  4) insert  5) delete  0) exit")
        choice = input("choice: ").strip()

        if choice == "0":
            break

        elif choice == "1":
            name = input("name: ").strip()
            pid = tree.search(encode_name(name))  # exact search by encoded key
            if pid:
                print_rows([db_get_person(conn, pid)])
            else:
                print("not found")

        elif choice == "2":
            name = input("name: ").strip()
            # range query: all encoded keys >= given key
            ids = tree.range_greater_equal(encode_name(name))
            rows = [db_get_person(conn, pid) for pid in ids]
            print_rows(rows)

        elif choice == "3":
            name = input("name: ").strip()
            key = encode_name(name)

            # if the tree implements "<=" directly, use it
            if hasattr(tree, "range_less_equal"):
                ids = tree.range_less_equal(key)
            else:
                # fallback: take everything from the minimum key and filter in Python
                all_ids = tree.range_greater_equal(encode_name(""))  # minimal key
                ids = []
                for pid in all_ids:
                    row = db_get_person(conn, pid)
                    if row and encode_name(row[1]) <= key:  # row[1] = full_name
                        ids.append(pid)

            rows = [db_get_person(conn, pid) for pid in ids]
            rows = [r for r in rows if r]
            rows.sort(key=lambda r: encode_name(r[1]))  # keep output in name order
            print_rows(rows)

        elif choice == "4":
            full_name = input("name: ").strip()
            phone = input("phone: ").strip()

            pid = db_insert_person(conn, full_name, phone)
            tree.insert(encode_name(full_name), pid)  # update the index in memory too
            print("inserted:", pid)

        elif choice == "5":
            name = input("name: ").strip()
            key = encode_name(name)
            pid = tree.search(key)

            if not pid:
                print("not found")
                continue

            # delete from DB (source of truth)
            db_delete_person(conn, pid)
            tree = rebuild_tree(conn)
            print("deleted:", pid)     
            


        else:
            print("unknown choice")

    conn.close()


if __name__ == "__main__":
    main()