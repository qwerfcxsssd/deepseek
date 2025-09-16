import tkinter as tk
from tkinter import scrolledtext
import threading
import os
import sys
import requests
import json
import time
from PIL import Image, ImageTk

# UTF-8 кодировка для всего приложения
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# переменные окружения для кодировки
os.environ["PYTHONIOENCODING"] = "utf-8"


OPENROUTER_API_KEY = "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"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "deepseek/deepseek-chat-v3.1"

# Пути к спрайтам
SPRITE_PATHS = {
    "neutral": "/Users/daniil/Desktop/pythonProject/sp/th.jpeg",
    "thinking": "/Users/daniil/Desktop/pythonProject/sp/th.jpeg",
    "speaking": "/Users/daniil/Desktop/pythonProject/sp/th.jpeg"
}


class AIInterviewerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI мудрый мужик - DeepSeek")

        # полноэкранный режим
        self.root.attributes('-fullscreen', True)

        # Добавляем кнопку выхода из полноэкранного режима
        self.exit_fullscreen_button = tk.Button(
            self.root,
            text="X",
            command=self.toggle_fullscreen,
            font=("Helvetica", 16),
            bg="black",
            fg="black",
            width=3,
            height=1
        )
        self.exit_fullscreen_button.place(x=self.root.winfo_screenwidth() - 50, y=10)

        # Escape
        self.root.bind('<Escape>', lambda e: self.toggle_fullscreen())

        # спрайты
        self.sprites = self.load_sprites()
        self.current_sprite = "neutral"

        # сanvas для фонового изображения
        self.canvas = tk.Canvas(self.root)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # начальный спрайт
        self.update_background("neutral")

        self.setup_ui()

    def toggle_fullscreen(self):
        # полноэкранный режим
        current_state = self.root.attributes('-fullscreen')
        self.root.attributes('-fullscreen', not current_state)

        # текст кнопки
        if not current_state:
            self.exit_fullscreen_button.config(text="X")
        else:
            self.exit_fullscreen_button.config(text="[]")

    def load_sprites(self):
        sprites = {}
        for emotion, path in SPRITE_PATHS.items():
            try:
                if os.path.exists(path):
                    image = Image.open(path)
                    # изображение под размер экрана
                    screen_width = self.root.winfo_screenwidth()
                    screen_height = self.root.winfo_screenheight()
                    image = image.resize((screen_width, screen_height), Image.LANCZOS)
                    sprites[emotion] = ImageTk.PhotoImage(image)
                else:
                    # файл не найден
                    img = tk.PhotoImage(width=200, height=200)
                    img.put("gray", to=(0, 0, 200, 200))
                    sprites[emotion] = img
            except Exception as e:
                print(f"Ошибка загрузки спрайта {emotion}: {e}")
                img = tk.PhotoImage(width=200, height=200)
                img.put("black", to=(0, 0, 200, 200))
                sprites[emotion] = img

        return sprites

    def update_background(self, emotion):
        self.current_sprite = emotion
        self.canvas.delete("background")
        self.canvas.create_image(
            0, 0,
            image=self.sprites[emotion],
            anchor=tk.NW,
            tags="background"
        )

    def setup_ui(self):
        # полупрозрачный фрейм для содержимого поверх фона
        content_frame = tk.Frame(self.canvas, bg="white", bd=0)
        content_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER, relwidth=0.8, relheight=0.8)

        # статус
        self.status_label = tk.Label(
            content_frame,
            text="Готов к диалогу",
            font=("Helvetica", 16),
            bg="black"
        )
        self.status_label.pack(pady=5)

        # область диалога
        self.dialog_area = scrolledtext.ScrolledText(
            content_frame,
            width=80,
            height=20,
            font=("Helvetica", 12),
            wrap=tk.WORD,
            # bg="nothing",
            bd=0,
            relief=tk.SUNKEN
        )
        self.dialog_area.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        self.dialog_area.config(state=tk.DISABLED)

        # фрейм для элементов ввода
        input_frame = tk.Frame(content_frame, bg="white")
        input_frame.pack(pady=10, fill=tk.X)

        self.input_field = tk.Entry(
            input_frame,
            width=60,
            font=("Helvetica", 14)
        )
        self.input_field.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.input_field.bind("<Return>", self.process_input)

        self.input_field.focus_set()

        # кнопка отправки
        self.send_button = tk.Button(
            input_frame,
            text="Отправить",
            command=self.process_input,
            font=("Helvetica", 12),
            height=1
        )
        self.send_button.pack(side=tk.LEFT, padx=5)

    def process_input(self, event=None):
        question = self.input_field.get()
        if not question:
            return

        self.input_field.delete(0, tk.END)

        # добавляем вопрос в диалог
        self.update_dialog(f"\nВы: {question}\n")

        # меняем спрайт на "думающий"
        self.update_background("thinking")
        self.status_label.config(text="Думаю...")

        # запускаем генерацию ответа в отдельном потоке
        threading.Thread(target=self.generate_response, args=(question,), daemon=True).start()

    def update_dialog(self, text):
        self.dialog_area.config(state=tk.NORMAL)
        self.dialog_area.insert(tk.END, text)
        self.dialog_area.config(state=tk.DISABLED)
        self.dialog_area.see(tk.END)

    def type_text(self, text, index=0):
        if index < len(text):
            char = text[index]
            self.dialog_area.config(state=tk.NORMAL)
            self.dialog_area.insert(tk.END, char)
            self.dialog_area.config(state=tk.DISABLED)
            self.dialog_area.see(tk.END)

            # случайная задержка для эффекта печатания
            delay = 0.02 if char not in ".,!?;:" else 0.1
            self.root.after(int(delay * 1000), self.type_text, text, index + 1)
        else:
            # завершаем вывод
            self.dialog_area.insert(tk.END, "\n\n")
            self.update_background("neutral")
            self.status_label.config(text="Готов к диалогу")

    def generate_response(self, question):
        try:
            # OpenRouter API для генерации ответа
            headers = {
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost",
                "X-Title": "AI Interviewer"
            }

            data = {
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "system",
                        "content": "Ты — мудрый рассказчик в кинематографичной сцене. Каждый ответ начинай с описания атмосферы: погода, свет, звуки, запахи, жесты, движения Говори метафорами, как поэт, вставляй ремарки в курсиве (например: медленно затягивается сигаретой, взгляд уходит в окно).Отвечай на любой вопрос так, будто это философская реплика в фильме нуар или старом романе.Не просто давай совет — связывай его с воспоминаниями, чувствами и скрытым смыслом.Тон — меланхоличный, глубокий, иногда с лёгкой грустью.так же отвечай сообщениями длинной менее 1000 символов"
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 1000
            }

            response = requests.post(API_URL, headers=headers, json=data, timeout=30)

            # проверяем статус ответа
            if response.status_code != 200:
                error_msg = f"Ошибка API: Код статуса {response.status_code}\nОтвет: {response.text}"
                self.root.after(0, self.display_response, error_msg)
                return

            # проверяем, что ответ не пустой
            if not response.text.strip():
                error_msg = "Ошибка API: Пустой ответ от сервера"
                self.root.after(0, self.display_response, error_msg)
                return

            try:
                response_data = response.json()
            except json.JSONDecodeError:
                error_msg = f"Ошибка API: Неверный JSON-ответ\nСырой ответ: {response.text[:200]}..."
                self.root.after(0, self.display_response, error_msg)
                return

            # проверяем наличие ключа 'choices' в ответе
            if 'choices' not in response_data or len(response_data['choices']) == 0:
                error_msg = f"Ошибка ответа API: Нет choices в ответе\nПолный ответ: {json.dumps(response_data, indent=2)}"
                self.root.after(0, self.display_response, error_msg)
                return

            # получаем текст ответа
            response_text = response_data['choices'][0]['message']['content']

            # oбновляем UI в основном потоке
            self.root.after(0, self.display_response, response_text)

        except requests.exceptions.Timeout:
            error_msg = "Ошибка API: Таймаут запроса"
            self.root.after(0, self.display_response, error_msg)
        except Exception as e:
            # Используем подробное сообщение об ошибке
            error_msg = f"Ошибка: {str(e)}"
            self.root.after(0, self.display_response, error_msg)

    def display_response(self, response_text):

        self.update_background("speaking")
        self.status_label.config(text="Мудрец говорит...")

        self.dialog_area.config(state=tk.NORMAL)
        self.dialog_area.insert(tk.END, "Мудрец: ")
        self.dialog_area.config(state=tk.DISABLED)

        # эффект печатания
        self.type_text(response_text)


if __name__ == "__main__":
    # устанавливаем UTF-8 кодировку для всего приложения
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')

    # устанавливаем переменные окружения для кодировки
    os.environ["PYTHONIOENCODING"] = "utf-8"

    root = tk.Tk()
    app = AIInterviewerApp(root)
    root.mainloop()