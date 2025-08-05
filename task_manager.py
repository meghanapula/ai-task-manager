import json
import os
from tabulate import tabulate

TASKS_FILE = "tasks.json"

def load_tasks():
    if not os.path.exists(TASKS_FILE):
        return []
    with open(TASKS_FILE, "r") as f:
        return json.load(f)

def save_tasks(tasks):
    with open(TASKS_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

def add_task():
    name = input("Enter task description: ").strip()
    print("Status options: 1. Completed  2. In Progress  3. Not Started")
    status_input = input("Choose status (1/2/3): ").strip()
    status_map = {"1": "Completed", "2": "In Progress", "3": "Not Started"}
    status = status_map.get(status_input, "Not Started")
    tasks = load_tasks()
    tasks.append({"task": name, "status": status})
    save_tasks(tasks)
    print("✅ Task added!")

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("No tasks found.")
        return
    print("\n📋 All Tasks:\n")
    print(tabulate([[t["task"], t["status"]] for t in tasks], headers=["Task", "Status"], tablefmt="github"))

def update_task():
    tasks = load_tasks()
    if not tasks:
        print("No tasks to update.")
        return
    list_tasks()
    try:
        idx = int(input("Enter task number to update (starting from 1): ")) - 1
        if idx < 0 or idx >= len(tasks):
            print("Invalid number.")
            return
        print("Status options: 1. Completed  2. In Progress  3. Not Started")
        new_status = input("Choose new status (1/2/3): ").strip()
        status_map = {"1": "Completed", "2": "In Progress", "3": "Not Started"}
        tasks[idx]["status"] = status_map.get(new_status, tasks[idx]["status"])
        save_tasks(tasks)
        print("✅ Task updated.")
    except ValueError:
        print("Invalid input.")

def main():
    while True:
        print("\nTask Manager CLI")
        print("1. Add Task")
        print("2. View Tasks")
        print("3. Update Task")
        print("4. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            add_task()
        elif choice == "2":
            list_tasks()
        elif choice == "3":
            update_task()
        elif choice == "4":
            break
        else:
            print("Invalid option.")

if __name__ == "__main__":
    main()
