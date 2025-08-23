import random
import os
import json
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# Supported integration types
INTEGRATION_TYPES = [
    "polynomial",
    "trigonometric",
    "exponential",
    "logarithmic",
    "by_parts"
]

class ProgressTracker:
    """
    Tracks the student's progress and stores it in a JSON file.
    """
    def __init__(self, student_name):
        self.student_name = student_name
        self.file_path = f"integration_progress_{self.student_name.lower().replace(' ', '_')}.json"
        self.stats = {itype: {"asked": 0, "correct": 0} for itype in INTEGRATION_TYPES}
        self.load()

    def update(self, itype, correct):
        self.stats[itype]["asked"] += 1
        if correct:
            self.stats[itype]["correct"] += 1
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
        for itype, data in self.stats.items():
            asked = data["asked"]
            correct = data["correct"]
            accuracy = (correct / asked * 100) if asked else 0
            summary[itype] = {"asked": asked, "correct": correct, "accuracy": accuracy}
        return summary

class IntegrationTutor:
    """
    Main class for the Integration Tutor app.
    """
    def __init__(self):
        self.student_name = ""
        self.progress = None
        self.study_plan = None
        self.study_queue = []

    def greet(self):
        print("Welcome to the Integration Tutor!")
        self.student_name = input("What's your name? ").strip().title()
        if not self.progress or self.progress.student_name != self.student_name:
            self.progress = ProgressTracker(self.student_name)
        print(f"\nHello, {self.student_name}! Let's get started.\n")

    def main_menu(self):
        print("\nWhat would you like to do?")
        print("1. Study (follow my plan)")
        print("2. Practice (choose integration type)")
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

    def choose_integration_type(self):
        print("Which type of integration would you like to practice?")
        for i, itype in enumerate(INTEGRATION_TYPES, 1):
            print(f"{i}. {itype.title()}")
        print(f"{len(INTEGRATION_TYPES)+1}. Mixed")
        while True:
            choice = input("Enter the number of your choice: ").strip()
            if choice.isdigit():
                choice = int(choice)
                if 1 <= choice <= len(INTEGRATION_TYPES):
                    return INTEGRATION_TYPES[choice-1]
                elif choice == len(INTEGRATION_TYPES)+1:
                    return "mixed"
            print("Invalid choice. Please try again.")

    def generate_problem(self, itype):
        # For 'mixed', pick a random type
        actual_type = itype
        if itype == "mixed":
            actual_type = random.choice(INTEGRATION_TYPES)
        # Ask the AI to generate a random integration problem of the given type
        prompt = (
            f"Generate a random definite or indefinite integration problem of type '{actual_type}'. "
            "Return the problem as LaTeX and the correct answer as LaTeX. "
            "Format: {\"problem\": \"...\", \"answer\": \"...\"}"
        )
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )
            import re, json as pyjson
            content = chat_completion.choices[0].message.content.strip()
            match = re.search(r'\{.*\}', content, re.DOTALL)
            if match:
                prob_obj = pyjson.loads(match.group(0))
                return actual_type, prob_obj.get("problem", ""), prob_obj.get("answer", "")
            else:
                return actual_type, "Could not generate problem.", ""
        except Exception as e:
            return actual_type, f"Error generating problem: {e}", ""

    def get_ai_feedback(self, problem, user_answer, correct_answer, correct):
        if correct:
            prompt = (
                f"A student just solved this integration problem correctly: {problem} = {user_answer}.\n"
                "Give a short, encouraging message and briefly explain why the answer is correct."
            )
        else:
            prompt = (
                f"A student tried to solve this integration problem: {problem} = {user_answer} (correct answer: {correct_answer}).\n"
                "Give a supportive message and explain step-by-step how to solve the problem."
            )
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )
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
        for itype, data in summary.items():
            print(f"{itype.title()}: {data['correct']}/{data['asked']} correct ({data['accuracy']:.1f}% accuracy)")
        print()

    def generate_study_plan(self):
        summary = self.progress.get_summary() if self.progress else {}
        prompt = (
            f"A student named {self.student_name} just completed an integration practice session. "
            f"Here are their stats:\n"
        )
        for itype, data in summary.items():
            prompt += f"- {itype.title()}: {data['correct']}/{data['asked']} correct ({data['accuracy']:.1f}% accuracy)\n"
        prompt += (
            "Based on this, write a short, supportive study plan for the next week. "
            "Give daily recommendations, focusing on weak areas and suggesting how to advance in strong areas. "
            "Also, return a JSON list of 10 practice tasks for the student to follow, each task should specify the integration type, and a short description. "
            "Format: {\"plan\": \"...\", \"tasks\": [ {\"type\": \"polynomial\", \"description\": \"Practice basic polynomial integrals\"}, ... ] }"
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
                match = re.search(r'\{.*\}', content, re.DOTALL)
                if match:
                    try:
                        plan_obj = pyjson.loads(match.group(0))
                        self.study_plan = plan_obj.get("plan", "")
                        self.study_queue = plan_obj.get("tasks", [])
                        print(self.study_plan)
                        print("\nToday's study tasks:")
                        for i, task in enumerate(self.study_queue, 1):
                            print(f"{i}. {task['description']} (Type: {task['type']})")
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
                itype = self.choose_integration_type()
                while True:
                    actual_type, problem, answer = self.generate_problem(itype)
                    print(f"\nIntegration Problem ({actual_type.title()}):")
                    print(f"∫ {problem}")
                    user_input = input("Enter your answer (LaTeX or plain): ").strip()
                    if user_input.lower() in ("quit", "exit", "menu"):
                        break
                    # For now, just check if the answer matches exactly (could be improved with symbolic math)
                    correct = (user_input.strip() == answer.strip())
                    if self.progress:
                        self.progress.update(actual_type, correct)
                    feedback = self.get_ai_feedback(problem, user_input, answer, correct)
                    print(feedback)
            elif action == "study":
                if not self.study_queue:
                    print("No study plan found. Generating a new one...")
                    self.generate_study_plan()
                    if not self.study_queue:
                        print("Could not generate a study plan. Try again later.")
                        continue
                for i, task in enumerate(self.study_queue, 1):
                    itype = task.get("type", "polynomial")
                    desc = task.get("description", "")
                    print(f"\nTask {i}: {desc} (Type: {itype})")
                    actual_type, problem, answer = self.generate_problem(itype)
                    print(f"∫ {problem}")
                    user_input = input("Enter your answer (LaTeX or plain): ").strip()
                    if user_input.lower() in ("quit", "exit", "menu"):
                        break
                    correct = (user_input.strip() == answer.strip())
                    if self.progress:
                        self.progress.update(actual_type, correct)
                    feedback = self.get_ai_feedback(problem, user_input, answer, correct)
                    print(feedback)
                print("\nEnd of today's study tasks.")
            elif action == "profile":
                self.show_profile()

    def show_profile(self):
        if not self.progress:
            print("No profile data available.")
            return
        summary = self.progress.get_summary()
        prompt = (
            f"A student named {self.student_name} has the following stats from their integration practice session:\n"
        )
        for itype, data in summary.items():
            prompt += f"- {itype.title()}: {data['correct']}/{data['asked']} correct ({data['accuracy']:.1f}% accuracy)\n"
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
    IntegrationTutor().run()
