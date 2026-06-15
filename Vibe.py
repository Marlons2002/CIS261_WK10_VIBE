#!/usr/bin/env python3
"""Student record manager using a Student class and pipe-delimited file format."""

import sys
import termios
import tty
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

RECORDS_FILE = "student_grades.txt"
GRADE_SCALE = [
    (90, "A"),
    (80, "B"),
    (70, "C"),
    (60, "D"),
    (0, "F"),
]

# Option B: Use a Student class with attributes for name, id, test scores, average, and grade.
@dataclass
class Student:
    name: str
    student_id: str
    test1: float
    test2: float
    test3: float
    average: float = field(init=False)
    grade: str = field(init=False)

    def __post_init__(self) -> None:
        self.calculate_average_and_grade()

    def calculate_average_and_grade(self) -> None:
        self.average = round((self.test1 + self.test2 + self.test3) / 3.0, 2)
        self.grade = self.calculate_letter_grade()

    def calculate_letter_grade(self) -> str:
        for threshold, letter in GRADE_SCALE:
            if self.average >= threshold:
                return letter
        return "F"

    def to_record_line(self) -> str:
        return (
            f"{self.name}|{self.student_id}|{self.test1:.2f}|{self.test2:.2f}|"
            f"{self.test3:.2f}|{self.average:.2f}|{self.grade}\n"
        )

    @classmethod
    def from_record_line(cls, line: str) -> Optional["Student"]:
        parts = line.strip().split("|")
        if len(parts) != 7:
            return None
        name, student_id, s1, s2, s3, _, _ = parts
        try:
            return cls(name=name, student_id=student_id, test1=float(s1), test2=float(s2), test3=float(s3))
        except ValueError:
            return None


class StudentRecordManager:
    def __init__(self) -> None:
        self.students: List[Student] = []

    def add_student(self, student: Student) -> None:
        if any(s.student_id == student.student_id for s in self.students):
            raise ValueError(f"Student ID '{student.student_id}' already exists.")
        self.students.append(student)

    def find_by_id(self, student_id: str) -> Optional[Student]:
        student_id = student_id.strip()
        return next((s for s in self.students if s.student_id == student_id), None)

    def search_by_name(self, query: str) -> List[Student]:
        normalized = query.strip().lower()
        return [s for s in self.students if normalized in s.name.lower()]

    def update_score(self, student_id: str, test_number: int, score: float) -> None:
        student = self.find_by_id(student_id)
        if student is None:
            raise KeyError(f"Student ID '{student_id}' not found.")
        if test_number == 1:
            student.test1 = score
        elif test_number == 2:
            student.test2 = score
        elif test_number == 3:
            student.test3 = score
        else:
            raise ValueError("Test number must be 1, 2, or 3.")
        student.calculate_average_and_grade()

    def remove_student(self, student_id: str) -> None:
        student = self.find_by_id(student_id)
        if student is None:
            raise KeyError(f"Student ID '{student_id}' not found.")
        self.students.remove(student)

    def all_students(self) -> List[Student]:
        return sorted(self.students, key=lambda student: student.name)

    def class_statistics(self) -> Optional[dict]:
        students_with_scores = [s for s in self.students if s.average is not None]
        if not students_with_scores:
            return None
        averages = [s.average for s in students_with_scores]
        return {
            "highest": max(averages),
            "lowest": min(averages),
            "class_avg": round(sum(averages) / len(averages), 2),
        }

    def load_records(self, filename: str = RECORDS_FILE) -> str:
        path = Path(filename)
        if not path.exists():
            return f"No existing file found; starting with an empty student list."
        try:
            with path.open("r", encoding="utf-8") as file:
                self.students = []
                skipped = 0
                for line in file:
                    student = Student.from_record_line(line)
                    if student is not None:
                        self.students.append(student)
                    else:
                        skipped += 1
            message = f"Loaded {len(self.students)} students from '{filename}'."
            if skipped:
                message += f" Skipped {skipped} invalid record(s)."
            return message
        except OSError as error:
            return f"Error loading records: {error}"

    def save_records(self, filename: str = RECORDS_FILE) -> str:
        try:
            with Path(filename).open("w", encoding="utf-8") as file:
                for student in self.all_students():
                    file.write(student.to_record_line())
            return f"Student records saved to '{filename}'."
        except OSError as error:
            return f"Error saving records: {error}"


def get_single_character() -> str:
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        char = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return char


def read_menu_choice(prompt: str) -> str:
    print(prompt, end="", flush=True)
    choice = get_single_character()
    if choice == "\x1b":
        return "ESC"
    print(choice)
    return choice


def prompt_nonempty(prompt: str) -> str:
    while True:
        value = input(prompt).strip()
        if value.upper() == "ESC":
            raise KeyboardInterrupt
        if value:
            return value
        print("Please enter a non-empty value.")


def prompt_score(prompt: str) -> float:
    while True:
        value = input(prompt).strip()
        if value.upper() == "ESC":
            raise KeyboardInterrupt
        try:
            score = float(value)
            if score < 0 or score > 100:
                raise ValueError
            return round(score, 2)
        except ValueError:
            print("Please enter a score between 0 and 100.")


def prompt_student() -> Student:
    name = prompt_nonempty("Enter student name: ")
    student_id = prompt_nonempty("Enter student ID: ")
    test1 = prompt_score("Enter score for Test 1: ")
    test2 = prompt_score("Enter score for Test 2: ")
    test3 = prompt_score("Enter score for Test 3: ")
    return Student(name=name, student_id=student_id, test1=test1, test2=test2, test3=test3)


def print_header() -> None:
    print("Name                 | ID         | Test1  | Test2  | Test3  | Average | Grade")
    print("---------------------+------------+--------+--------+--------+---------+-------")


def print_student(student: Student) -> None:
    print(
        f"{student.name:<20} | {student.student_id:<10} | "
        f"{student.test1:>6.2f} | {student.test2:>6.2f} | {student.test3:>6.2f} | "
        f"{student.average:>7.2f} | {student.grade:>5}"
    )


def display_all_students(manager: StudentRecordManager) -> None:
    students = manager.all_students()
    if not students:
        print("There are no student records to display.")
        return
    print_header()
    for student in students:
        print_student(student)


def display_statistics(manager: StudentRecordManager) -> None:
    stats = manager.class_statistics()
    if stats is None:
        print("No class statistics available because no valid students are loaded.")
        return
    print(f"Highest average: {stats['highest']:.2f}")
    print(f"Lowest average:  {stats['lowest']:.2f}")
    print(f"Class average:   {stats['class_avg']:.2f}")


def update_student_score(manager: StudentRecordManager) -> None:
    student_id = prompt_nonempty("Enter student ID: ")
    student = manager.find_by_id(student_id)
    if student is None:
        print(f"No student found with ID '{student_id}'.")
        return
    try:
        test_number = int(prompt_nonempty("Enter test number (1-3): "))
        score = prompt_score("Enter new score: ")
        manager.update_score(student_id, test_number, score)
        print(f"Updated test {test_number} for student '{student.name}'.")
    except ValueError:
        print("Please enter a valid test number: 1, 2, or 3.")


def delete_student(manager: StudentRecordManager) -> None:
    student_id = prompt_nonempty("Enter student ID to remove: ")
    try:
        manager.remove_student(student_id)
        print(f"Student ID '{student_id}' removed from records.")
    except KeyError as error:
        print(error)


def run_menu() -> None:
    manager = StudentRecordManager()
    message = manager.load_records()
    print(message)

    while True:
        print("\nStudent Record Manager")
        print("1. Add new student record")
        print("2. Search student by name")
        print("3. Display all students")
        print("4. Display class statistics")
        print("5. Update a student score")
        print("6. Remove a student")
        print("7. Save student records")
        print("8. Reload records from file")
        print("Press ESC to exit")
        choice = read_menu_choice("Choose an option: ")

        if choice == "ESC":
            print("\nExiting program and saving records.")
            print(manager.save_records())
            break

        try:
            if choice == "1":
                student = prompt_student()
                manager.add_student(student)
                print(f"Added student '{student.name}' (ID: {student.student_id}).")
            elif choice == "2":
                query = prompt_nonempty("Enter name or part of name to search: ")
                matches = manager.search_by_name(query)
                if not matches:
                    print("No students matched that name.")
                else:
                    print_header()
                    for student in matches:
                        print_student(student)
            elif choice == "3":
                display_all_students(manager)
            elif choice == "4":
                display_statistics(manager)
            elif choice == "5":
                update_student_score(manager)
            elif choice == "6":
                delete_student(manager)
            elif choice == "7":
                print(manager.save_records())
            elif choice == "8":
                print(manager.load_records())
            else:
                print("Invalid option. Please choose 1-8 or press ESC.")
        except KeyboardInterrupt:
            print("\nOperation cancelled by user.")
        except ValueError as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    run_menu()
