import random
import os
import json
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# Supported operations
OPERATIONS = {
    "addition": "+",
    "subtraction": "-",
    "multiplication": "*",
    "division": "//",
    "modulus": "%"
}

# Difficulty levels (number ranges)
DIFFICULTY_LEVELS = [
    (1, 10),
    (5, 25),
    (10, 50),
    (25, 100),
    (50, 200)
]

class ProgressTracker:
    """
    Tracks the student's progress and stores it in a JSON file.
    """
    def __init__(self, student_name):
        self.student_name = student_name
        self.file_path = f"progress_{self.student_name.lower().replace(' ', '_')}.json"
        self.stats = {op: {"asked": 0, "correct": 0} for op in OPERATIONS}
        self.load()

    def update(self, operation, correct):
        self.stats[operation]["asked"] += 1
        if correct:
            self.stats[operation]["correct"] += 1
        self.save()

    def save(self):
        data = {"student": self.student_name, "stats": self.stats}
        with open(self.file_path, "w") as f:
            json.dump(data, f, indent=2)

    def load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r") as f:
                    data = json.load(f)
                    if "stats" in data:
                        self.stats = data["stats"]
            except Exception:
                pass

    def get_summary(self):
        summary = {}
        for op, data in self.stats.items():
            asked = data["asked"]
            correct = data["correct"]
            accuracy = (correct / asked * 100) if asked else 0
            summary[op] = {"asked": asked, "correct": correct, "accuracy": accuracy}
        return summary

class MathTutor:
    """
    Main class for the Math Tutor app.
    """
    def __init__(self):
        self.student_name = ""
        self.difficulty = 0  # Index in DIFFICULTY_LEVELS
        self.progress = None
        self.study_plan = None
        self.study_queue = []

    def greet(self):
        print("Welcome to the Personalized Math Tutor!")
        self.student_name = input("What's your name? ").strip().title()
        if not self.progress or self.progress.student_name != self.student_name:
            self.progress = ProgressTracker(self.student_name)
        print(f"\nHello, {self.student_name}! Let's get started.\n")

    def main_menu(self):
        print("\nWhat would you like to do?")
        print("1. Study (follow my plan)")
        print("2. Practice (choose operation)")
        print("3. Show my profile (good things, bad things)")
        print("4. Quit")
        while True:
            choice = input("Enter the number of your choice: ").strip()
            if choice == "1":
                return "study"
            elif choice == "2":
                return "practice"
            elif choice == "3":
                return "profile"
            elif choice == "4":
                return "quit"
            print("Invalid choice. Please try again.")

    def choose_operation(self):
        print("Which operation would you like to practice?")
        for i, op in enumerate(OPERATIONS, 1):
            print(f"{i}. {op.title()}")
        print(f"{len(OPERATIONS)+1}. Mixed")
        while True:
            choice = input("Enter the number of your choice: ").strip()
            if choice.isdigit():
                choice = int(choice)
                if 1 <= choice <= len(OPERATIONS):
                    return list(OPERATIONS.keys())[choice-1]
                elif choice == len(OPERATIONS)+1:
                    return "mixed"
            print("Invalid choice. Please try again.")

    def generate_problem(self, operation):
        # Adjust number range based on difficulty
        low, high = DIFFICULTY_LEVELS[self.difficulty]
        op = operation
        if operation == "mixed":
            op = random.choice(list(OPERATIONS.keys()))
        a, b = random.randint(low, high), random.randint(low, high)
        # Avoid division by zero
        if op in ("division", "modulus"):
            b = random.randint(low, high) or 1
        question = f"{a} {OPERATIONS[op]} {b}"
        answer = eval(question)
        return op, question, answer

    def ai_adjust_difficulty(self, last_question, user_answer, correct, current_difficulty):
        # Ask the AI if the difficulty should be increased, decreased, or kept
        prompt = (
            f"A high school student just answered this question: {last_question}. "
            f"Their answer: {user_answer}. Was it correct? {'Yes' if correct else 'No'}. "
            f"Current difficulty level: {current_difficulty+1} (range {DIFFICULTY_LEVELS[current_difficulty]}). "
            "Should the difficulty be increased, decreased, or kept the same? "
            "Reply with one word: 'increase', 'decrease', or 'keep'."
        )
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )
            if chat_completion and chat_completion.choices and chat_completion.choices[0].message and chat_completion.choices[0].message.content:
                decision = chat_completion.choices[0].message.content.strip().lower()
                if decision == "increase" and self.difficulty < len(DIFFICULTY_LEVELS) - 1:
                    self.difficulty += 1
                    print("AI: Increasing difficulty!")
                elif decision == "decrease" and self.difficulty > 0:
                    self.difficulty -= 1
                    print("AI: Decreasing difficulty.")
                else:
                    print("AI: Keeping difficulty the same.")
            else:
                print("AI: Could not decide on difficulty.")
        except Exception as e:
            print(f"AI difficulty adjustment unavailable. (Error: {e})")

    def get_ai_feedback(self, question, user_answer, correct_answer, correct):
        if correct:
            prompt = (
                f"A high school student just solved this math problem correctly: {question} = {user_answer}.\n"
                "Give a short, encouraging message and briefly explain why the answer is correct."
            )
        else:
            prompt = (
                f"A high school student tried to solve this math problem: {question} = {user_answer} (correct answer: {correct_answer}).\n"
                "Give a supportive message and explain step-by-step how to solve the problem."
            )
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )
            # Defensive: check for response structure
            if chat_completion and chat_completion.choices and chat_completion.choices[0].message and chat_completion.choices[0].message.content:
                return chat_completion.choices[0].message.content.strip()
            else:
                return "AI feedback unavailable. (No content returned.)"
        except Exception as e:
            return f"AI feedback unavailable. (Error: {e})"

    def show_progress(self):
        if not self.progress:
            print("No progress to show.")
            return
        summary = self.progress.get_summary()
        print("\nSession Progress:")
        for op, data in summary.items():
            print(f"{op.title()}: {data['correct']}/{data['asked']} correct ({data['accuracy']:.1f}% accuracy)")
        print()

    def generate_study_plan(self):
        summary = self.progress.get_summary() if self.progress else {}
        prompt = (
            f"A high school student named {self.student_name} just completed a math practice session. "
            f"Here are their stats:\n"
        )
        for op, data in summary.items():
            prompt += f"- {op.title()}: {data['correct']}/{data['asked']} correct ({data['accuracy']:.1f}% accuracy)\n"
        prompt += (
            "Based on this, write a short, supportive study plan for the next week. "
            "Give daily recommendations, focusing on weak areas and suggesting how to advance in strong areas. "
            "Also, return a JSON list of 10 practice tasks for the student to follow, each task should specify the operation (addition, subtraction, etc.), the number range, and a short description. "
            "Format: {\"plan\": \"...\", \"tasks\": [ {\"operation\": \"addition\", \"range\": [1,10], \"description\": \"Practice single-digit addition\"}, ... ] }"
        )
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )
            print("\nPersonalized Study Plan:\n")
            if chat_completion and chat_completion.choices and chat_completion.choices[0].message and chat_completion.choices[0].message.content:
                import re, json as pyjson
                content = chat_completion.choices[0].message.content.strip()
                # Try to extract JSON from the response
                match = re.search(r'\{.*\}', content, re.DOTALL)
                if match:
                    try:
                        plan_obj = pyjson.loads(match.group(0))
                        self.study_plan = plan_obj.get("plan", "")
                        self.study_queue = plan_obj.get("tasks", [])
                        print(self.study_plan)
                        print("\nToday's study tasks:")
                        for i, task in enumerate(self.study_queue, 1):
                            print(f"{i}. {task['description']} (Operation: {task['operation']}, Range: {task['range']})")
                    except Exception:
                        print(content)
                else:
                    print(content)
            else:
                print("AI feedback unavailable. (No content returned.)")
        except Exception as e:
            print(f"Could not generate study plan. (Error: {e})")

    def run(self):
        self.greet()
        while True:
            action = self.main_menu()
            if action == "quit":
                self.show_progress()
                self.generate_study_plan()
                print("\nThank you for practicing! Goodbye.")
                return
            elif action == "practice":
                operation = self.choose_operation()
                while True:
                    op, question, answer = self.generate_problem(operation)
                    user_input = input(f"Solve: {question} = ").strip()
                    if user_input.lower() in ("quit", "exit", "menu"):
                        break
                    try:
                        user_answer = int(user_input)
                    except ValueError:
                        print("Please enter a valid integer answer.")
                        continue
                    correct = (user_answer == answer)
                    if self.progress:
                        self.progress.update(op, correct)
                    feedback = self.get_ai_feedback(question, user_answer, answer, correct)
                    print(feedback)
                    self.ai_adjust_difficulty(question, user_answer, correct, self.difficulty)
                    print()
            elif action == "study":
                if not self.study_queue:
                    print("No study plan found. Generating a new one...")
                    self.generate_study_plan()
                    if not self.study_queue:
                        print("Could not generate a study plan. Try again later.")
                        continue
                for i, task in enumerate(self.study_queue, 1):
                    op = task.get("operation", "addition")
                    rng = task.get("range", [1, 10])
                    desc = task.get("description", "")
                    print(f"\nTask {i}: {desc} (Operation: {op}, Range: {rng})")
                    # If op is 'mixed', pick a random operation
                    actual_op = op
                    if op == "mixed":
                        actual_op = random.choice(list(OPERATIONS.keys()))
                    a, b = random.randint(rng[0], rng[1]), random.randint(rng[0], rng[1])
                    # Avoid division/modulus by zero
                    if actual_op in ("division", "modulus"):
                        b = random.randint(rng[0], rng[1]) or 1
                    question = f"{a} {OPERATIONS[actual_op]} {b}"
                    answer = eval(question)
                    user_input = input(f"Solve: {question} = ").strip()
                    if user_input.lower() in ("quit", "exit", "menu"):
                        break
                    try:
                        user_answer = int(user_input)
                    except ValueError:
                        print("Please enter a valid integer answer.")
                        continue
                    correct = (user_answer == answer)
                    if self.progress:
                        self.progress.update(actual_op, correct)
                    feedback = self.get_ai_feedback(question, user_answer, answer, correct)
                    print(feedback)
                    self.ai_adjust_difficulty(question, user_answer, correct, self.difficulty)
                print("\nEnd of today's study tasks.")
            elif action == "profile":
                self.show_profile()
    def show_profile(self):
        if not self.progress:
            print("No profile data available.")
            return
        summary = self.progress.get_summary()
        # Ask AI to summarize good and bad things
        prompt = (
            f"A high school student named {self.student_name} has the following stats from their math practice session:\n"
        )
        for op, data in summary.items():
            prompt += f"- {op.title()}: {data['correct']}/{data['asked']} correct ({data['accuracy']:.1f}% accuracy)\n"
        prompt += (
            "Summarize the student's good things (strengths) and bad things (areas to improve) in a friendly, supportive way. "
            "Format: Good things: ... Bad things: ..."
        )
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )
            if chat_completion and chat_completion.choices and chat_completion.choices[0].message and chat_completion.choices[0].message.content:
                print("\nProfile Summary:")
                print(chat_completion.choices[0].message.content.strip())
            else:
                print("AI feedback unavailable. (No content returned.)")
        except Exception as e:
            print(f"Could not generate profile summary. (Error: {e})")

if __name__ == "__main__":
    MathTutor().run()
