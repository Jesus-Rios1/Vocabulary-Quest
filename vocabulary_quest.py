
# CIS 117 Final Project
# Vocab quest
# A vocabulary learning application using Gemini, SQLite, and Tkinter.

from google import genai
import json
import sqlite3
from tkinter import *
from tkinter import simpledialog, messagebox, scrolledtext


# Part 1: Learn new words

def generate_vocabulary(client, language, topic):
    """Generates 10 vocab words using Gemini."""

    prompt = f"""
    Generate exactly 10 beginner vocabulary words
    in {language} about {topic}.

    For each word, include:
    - word
    - translation
    - sentence
    - sentence_translation

    Return a JSON list of dictionaries.
    All translations have to be in English.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    return json.loads(response.text)


def display_vocabulary(vocabulary):
    """Displays vocab words and examples."""

    text = "\n--- Vocabulary List ---\n"

    for number, item in enumerate(vocabulary, start=1):
        text += f"\nWord {number}\n"
        text += f"Word: {item['word']}\n"
        text += f"Translation: {item['translation']}\n"
        text += f"Example: {item['sentence']}\n"
        text += f"English: {item['sentence_translation']}\n"

    return text


# Part 2: Take a quiz

def generate_quiz(client, vocabulary):
    """Generates five quiz questions using Gemini."""

    prompt = f"""
    Create exactly 5 multiple choice questions
    based on these vocabulary words:

    {json.dumps(vocabulary)}

    Each question must include:
    - question
    - options (a list of 4 possible answers)
    - answer (the correct answer as text)

    The answer must exactly match one of the options.
    Return a JSON list of dictionaries.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )

    quiz = json.loads(response.text)

    if len(quiz) != 5:
        raise ValueError("The quiz must contain 5 questions.")

    for item in quiz:
        if len(item["options"]) != 4:
            raise ValueError("Each question needs 4 options.")

        if item["answer"] not in item["options"]:
            raise ValueError("Invalid quiz answer.")

    return quiz


def take_quiz(quiz, window):
    """Asks questions and calculates the final score."""

    score = 0
    results = "\n--- Quiz Results ---\n"

    for number, item in enumerate(quiz, start=1):

        question = f"Question {number}\n\n"
        question += item["question"] + "\n\n"

        for index, option in enumerate(
                item["options"], start=1):
            question += f"{index}. {option}\n"

        choice = simpledialog.askinteger(
            "Vocabulary Quiz",
            question + "\nEnter your answer (1-4):",
            parent=window,
            minvalue=1,
            maxvalue=4
        )

        if choice is None:
            return None, "Quiz has been cancelled."

        selected = item["options"][choice - 1]

        results += f"\nQuestion {number}\n"
        results += item["question"] + "\n"
        results += f"Your answer: {selected}\n"
        results += f"Correct answer: {item['answer']}\n"

        if selected == item["answer"]:
            score += 1
            results += "Correct!\n"
        else:
            results += "Incorrect!\n"

    results += f"\nFinal score: {score}/{len(quiz)}\n"

    return score, results


# Part3: SQLite database

def create_database():
    """Creates a database to store learning results."""

    connection = sqlite3.connect("vocabulary.db")
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT,
            topic TEXT,
            vocabulary TEXT,
            score INTEGER
        )
    """)

    connection.commit()
    connection.close()


def save_results(language, topic, vocabulary, score):
    """Saves vocabulary and quiz results to SQLite."""

    connection = sqlite3.connect("vocabulary.db")
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO results
        (language, topic, vocabulary, score)
        VALUES (?, ?, ?, ?)
    """, (
        language,
        topic,
        json.dumps(vocabulary, ensure_ascii=False),
        score
    ))

    connection.commit()
    connection.close()


def load_results():
    """Retrieves saved vocabulary and quiz results."""

    connection = sqlite3.connect("vocabulary.db")
    cursor = connection.cursor()

    cursor.execute("""
        SELECT language, topic, vocabulary, score
        FROM results
        ORDER BY id DESC
    """)

    records = cursor.fetchall()

    connection.close()

    return records


# Part4: Graphical user interface

class Window:

    def __init__(self, window, client):
        """Creates the Vocabulary Quest window."""

        self.window = window
        self.client = client
        self.vocabulary = []
        self.language = ""
        self.topic = ""

        self.window.title("Vocabulary Quest")
        self.window.geometry("750x650")

        Label(
            self.window,
            text="Welcome to Vocabulary Quest!",
            font=("Arial", 22, "bold")
        ).pack(pady=15)

        Label(
            self.window,
            text="Enter a language:"
        ).pack()

        self.language_entry = Entry(
            self.window,
            width=30
        )
        self.language_entry.pack(pady=5)

        Label(
            self.window,
            text="Enter a topic:"
        ).pack()

        self.topic_entry = Entry(
            self.window,
            width=30
        )
        self.topic_entry.pack(pady=5)

        Button(
            self.window,
            text="Generate Vocabulary",
            command=self.learn_words
        ).pack(pady=5)

        self.quiz_button = Button(
            self.window,
            text="Take Quiz",
            command=self.start_quiz,
            state=DISABLED
        )
        self.quiz_button.pack(pady=5)

        Button(
            self.window,
            text="View Saved Results",
            command=self.view_results
        ).pack(pady=5)

        self.output = scrolledtext.ScrolledText(
            self.window,
            width=80,
            height=20,
            wrap=WORD
        )
        self.output.pack(
            padx=15,
            pady=10,
            fill=BOTH,
            expand=True
        )

        self.output.insert(
            END,
            "Choose a language and topic to begin.\n"
            "Example: Spanish and Food."
        )

        Button(
            self.window,
            text="Exit",
            command=self.window.destroy
        ).pack(pady=5)


    def learn_words(self):
        """Generates and displays vocabulary for the GUI."""

        self.language = self.language_entry.get().strip()
        self.topic = self.topic_entry.get().strip()

        if not self.language or not self.topic:
            messagebox.showwarning(
                "Missing Information",
                "Enter a language and topic."
            )
            return

        self.vocabulary = []
        self.quiz_button.config(state=DISABLED)

        self.output.delete("1.0", END)
        self.output.insert(END, "Generating vocabulary...")
        self.window.update_idletasks()

        try:
            vocabulary = generate_vocabulary(
                self.client,
                self.language,
                self.topic
            )

            if not isinstance(vocabulary, list):
                raise ValueError("Invalid vocabulary format.")

            if len(vocabulary) != 10:
                raise ValueError("Expected 10 vocabulary words.")

            text = display_vocabulary(vocabulary)

            save_results(
                self.language,
                self.topic,
                vocabulary,
                None
            )

            self.vocabulary = vocabulary

            self.output.delete("1.0", END)
            self.output.insert(END, text)
            self.output.insert(
                END,
                "\nClick Take Quiz when you are ready."
            )

            self.output.see("1.0")
            self.quiz_button.config(state=NORMAL)

        except Exception as error:
            self.output.delete("1.0", END)
            self.output.insert(
                END, "Unable to generate vocabulary."
            )
            messagebox.showerror("Error", str(error))


    def start_quiz(self):
        """Generates a quiz and saves the user's score."""

        if not self.vocabulary:
            messagebox.showwarning(
                "No Vocabulary",
                "Generate vocabulary before taking the quiz."
            )
            return

        try:
            quiz = generate_quiz(
                self.client,
                self.vocabulary
            )

            score, results = take_quiz(
                quiz,
                self.window
            )

            if score is None:
                return

            save_results(
                self.language,
                self.topic,
                self.vocabulary,
                score
            )

            self.output.delete("1.0", END)
            self.output.insert(END, results)
            self.output.insert(
                END,
                "\nResults saved successfully!"
            )

            messagebox.showinfo(
                "Quiz Complete",
                f"Your final score is {score}/{len(quiz)}"
            )

        except Exception as error:
            messagebox.showerror("Error", str(error))


    def view_results(self):
        """Displays previously saved learning results."""

        records = load_results()

        self.output.delete("1.0", END)
        self.output.insert(END, "--- Saved Results ---\n")

        if not records:
            self.output.insert(END, "\nNo saved results.")
            return

        for number, record in enumerate(records, start=1):

            language, topic, vocabulary, score = record

            self.output.insert(END, f"\nLesson {number}\n")
            self.output.insert(END, f"Language: {language}\n")
            self.output.insert(END, f"Topic: {topic}\n")

            if score is None:
                self.output.insert(
                    END, "Quiz not completed\n"
                )
            else:
                self.output.insert(
                    END, f"Score: {score}/5\n"
                )

            words = json.loads(vocabulary)

            self.output.insert(
                END,
                display_vocabulary(words)
            )

            self.output.insert(
                END,
                "\n--------------------------------\n"
            )

        self.output.see("1.0")


def main():
    """Runs the Vocabulary Quest application."""

    create_database()

    window = Tk()
    window.withdraw()

    api_key = simpledialog.askstring(
        "Gemini API Key",
        "Enter your Gemini API key:",
        parent=window,
        show="*"
    )

    if not api_key or not api_key.strip():
        window.destroy()
        return

    try:
        client = genai.Client(api_key=api_key.strip())

        window.deiconify()

        main_window = Window(window, client)

        window.mainloop()

    except Exception as error:
        messagebox.showerror("Error", str(error))
        window.destroy()


if __name__ == "__main__":
    main()

