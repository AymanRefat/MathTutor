# MathTutor

A personalized, AI-powered math tutor for high school students. Practice core math skills, get instant feedback, track your progress, and follow a study plan tailored to your needs.

## Features
- Practice addition, subtraction, multiplication, division, and modulus
- Adaptive difficulty (AI decides when to increase or decrease level)
- AI feedback and explanations for every answer
- Personalized study plan and daily tasks
- Progress tracking and profile summary (strengths and weaknesses)
- Console-based, no GUI

## Getting Started

### Prerequisites
- Python 3.8+
- [Groq API key](https://console.groq.com/keys)

### Installation
1. Clone this repository:
   ```sh
   git clone https://github.com/yourusername/MathTutor.git
   cd MathTutor
   ```
2. Create a virtual environment and activate it:
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```sh
   pip install -r requirements.txt
   ```
4. Create a `.env` file and add your Groq API key:
   ```sh
   echo "GROQ_API_KEY=your-groq-api-key-here" > .env
   ```

### Usage
Run the tutor:
```sh
python math_tutor.py
```

## License
MIT
