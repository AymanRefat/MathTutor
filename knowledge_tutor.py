import random
import os
import json
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# Example: Supported topics and subtopics (hierarchical)
TOPICS = {
    "basic algebra": [
        "arithmetic operations",
        "solving linear equations",
        "factoring quadratics"
    ],
    "integration": [
        "basic rules",
        "substitution",
        "by parts",
        "definite integrals"
    ],
    "trigonometry": [
        "basic identities",
        "solving triangles",
        "unit circle"
    ],
    "geometry": [
        "area and perimeter",
        "similarity and congruence",
        "circles"
    ]
}

class KnowledgeBase:
    """
    Stores what the student knows, updates after a starting test and as they learn.
    Tracks knowledge at the subtopic level.
    """
    def __init__(self, student_name):
        self.student_name = student_name
        self.file_path = f"knowledge_{self.student_name.lower().replace(' ', '_')}.json"
        # Structure: {topic: {subtopic: bool}}
        self.knowledge = {topic: {sub: False for sub in subtopics} for topic, subtopics in TOPICS.items()}
        self.load()

    def update(self, topic, subtopic, mastered):
        if topic in self.knowledge and subtopic in self.knowledge[topic]:
            self.knowledge[topic][subtopic] = mastered
            self.save()

    def save(self):
        data = {"student": self.student_name, "knowledge": self.knowledge}
        with open(self.file_path, "w") as f:
            json.dump(data, f, indent=2)

    def load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r") as f:
                    data = json.load(f)
                    if "knowledge" in data:
                        # Defensive: ensure structure is dict of dicts
                        loaded = data["knowledge"]
                        for topic, subtopics in TOPICS.items():
                            if topic not in loaded or not isinstance(loaded[topic], dict):
                                loaded[topic] = {sub: False for sub in subtopics}
                            else:
                                for sub in subtopics:
                                    if sub not in loaded[topic]:
                                        loaded[topic][sub] = False
                        self.knowledge = loaded
            except Exception:
                pass

    def get_known_subtopics(self):
        return [(topic, sub) for topic, subs in self.knowledge.items() for sub, mastered in subs.items() if mastered]

    def get_unknown_subtopics(self):
        return [(topic, sub) for topic, subs in self.knowledge.items() for sub, mastered in subs.items() if not mastered]

class KnowledgeTutor:
    """
    Tutor that uses a knowledge base to personalize learning and restricts AI explanations to known content.
    """
    def __init__(self):
        self.student_name = ""
        self.knowledge_base = None
        self.study_plan = None
        self.study_queue = []
        self.school_material = None  # Text from school books

    def greet(self):
        print("Welcome to the Knowledge Tutor!")
        self.student_name = input("What's your name? ").strip().title()
        if not self.knowledge_base or self.knowledge_base.student_name != self.student_name:
            self.knowledge_base = KnowledgeBase(self.student_name)
        print(f"\nHello, {self.student_name}! Let's get started.\n")

    def load_school_material(self):
        # For demo: load from a file, or set as a string
        path = "school_material.txt"
        if os.path.exists(path):
            with open(path, "r") as f:
                self.school_material = f.read()
        else:
            self.school_material = ""  # Or set to a default string

    def starting_test(self):
        print("Let's start with a quick test to see what you know!")
        for topic, subtopics in TOPICS.items():
            for sub in subtopics:
                print(f"\nTopic: {topic.title()} > {sub.title()}")
                # Ask AI to generate a diagnostic question for the subtopic
                prompt = (
                    f"Generate a diagnostic question to test if a student understands the subtopic '{sub}' in {topic}. "
                    "Return the question and the correct answer as JSON: {\"question\": \"...\", \"answer\": \"...\"}"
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
                        qobj = pyjson.loads(match.group(0))
                        print(qobj.get("question", ""))
                        user_input = input("Your answer: ").strip()
                        correct = (user_input.strip().lower() == qobj.get("answer", "").strip().lower())
                        if correct:
                            print("Correct!")
                            self.knowledge_base.update(topic, sub, True)
                        else:
                            print(f"Not quite. The correct answer is: {qobj.get('answer','')}")
                            self.knowledge_base.update(topic, sub, False)
                    else:
                        print("Could not generate diagnostic question.")
                except Exception as e:
                    print(f"Error: {e}")

    def get_ai_feedback(self, question, user_answer, correct_answer, correct):
        # Restrict AI to only use school material and known subtopics
        known = [f"{t} > {s}" for t, s in self.knowledge_base.get_known_subtopics()]
        unknown = [f"{t} > {s}" for t, s in self.knowledge_base.get_unknown_subtopics()]
        prompt = (
            f"You are a tutor. The school material is: {self.school_material}\n"
            f"The student knows: {', '.join(known)}\n"
            f"The student does NOT know: {', '.join(unknown)}\n"
            f"Question: {question}\nStudent's answer: {user_answer}\nCorrect answer: {correct_answer}\n"
            "Give feedback and explanation using ONLY the school material and the student's known subtopics. "
            "If the explanation requires unknown subtopics, say 'This is advanced and we will learn it later.'"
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

    def run(self):
        self.greet()
        self.load_school_material()
        self.starting_test()
        print("\nYour knowledge profile has been set!")
        # Example: ask a question from a known topic
        known = self.knowledge_base.get_known_subtopics()
        if not known:
            print("You need to learn some basics first!")
            return
        topic, sub = random.choice(known)
        print(f"\nLet's practice {topic} > {sub}!")
        # Ask AI to generate a practice question for the subtopic
        prompt = (
            f"Generate a practice question for the subtopic '{sub}' in {topic}. "
            "Return the question and the correct answer as JSON: {\"question\": \"...\", \"answer\": \"...\"}"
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
                qobj = pyjson.loads(match.group(0))
                print(qobj.get("question", ""))
                user_input = input("Your answer: ").strip()
                correct = (user_input.strip().lower() == qobj.get("answer", "").strip().lower())
                print(self.get_ai_feedback(qobj.get("question", ""), user_input, qobj.get("answer", ""), correct))
            else:
                print("Could not generate practice question.")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    KnowledgeTutor().run()
