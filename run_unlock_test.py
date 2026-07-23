from engine.unlock_logic import check_and_unlock_dependencies

def main():
    print("Running Unlock Logic Test...")

    student_id = 1  # change if needed

    check_and_unlock_dependencies(student_id)

    print("Unlock logic executed successfully.")

if __name__ == "__main__":
    main()