import speech_recognition as sr
import datetime
import webbrowser
import os
import subprocess
import time
import requests
import json
from newsapi import NewsApiClient
from gtts import gTTS
import pygame
import pywhatkit

# --- CONFIGURATION ---
ASSISTANT_NAME = "jarvis"
NEWS_API_KEY = "a2704a0767cd4c52a3999918ecd61f59"
OPENROUTER_API_KEY = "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"
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "deepseek-ai/deepseek-chat"

# Configure app paths
apps = {
    'vscode': r'C:\Users\YOUR_USERNAME\AppData\Local\Programs\Microsoft VS Code\Code.exe',
    'notepad': r'C:\Windows\System32\notepad.exe',
    'telegram': r'C:\Users\yashh\AppData\Roaming\Telegram Desktop\Telegram.exe',
    'chrome':   r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    'edge':     r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    'calculator': '/System/Applications/Calculator.app',
    'safari': '/System/Applications/Safari.app',
}

# --- INITIALIZATION ---
try:
    newsapi = NewsApiClient(api_key=NEWS_API_KEY)
except Exception as e:
    print(f"News API Initialization failed. Please check your API key. Error: {e}")
    newsapi = None

# --- HELPER FUNCTIONS ---
def speak(text):
    if not text:
        return
    print(f"Jarvis: {text}")
    try:
        tts = gTTS(text=text, lang='en-in', slow=False)
        temp_audio_file = "jarvis_response.mp3"
        tts.save(temp_audio_file)
        pygame.mixer.music.load(temp_audio_file)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(5)
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        time.sleep(0.2)
        os.remove(temp_audio_file)
    except Exception as e:
        print(f"Error in text-to-speech: {e}")
        print("Could not speak due to an error. Check your internet connection.")

def greet():
    hour = datetime.datetime.now().hour
    if 0 <= hour < 12:
        speak("Good morning, sir.")
    elif 12 <= hour < 18:
        speak("Good afternoon, sir.")
    else:
        speak("Good evening, sir.")
    speak("I am Jarvis. How may I assist you today?")

def take_command():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening for command...")
        recognizer.pause_threshold = 1
        recognizer.adjust_for_ambient_noise(source)
        try:
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)
            print("Recognizing...")
            command = recognizer.recognize_google(audio, language='en-in')
            print(f"User said: {command}\n")
            return command.lower()
        except sr.UnknownValueError:
            print("Sorry, I did not understand that.")
            return "none"
        except sr.RequestError as e:
            speak("There was an error with the speech recognition service.")
            print(f"Could not request results; {e}")
            return "none"
        except sr.WaitTimeoutError:
            print("Listening timed out.")
            return "none"
        except Exception as e:
            print(f"An unexpected error occurred during command recognition: {e}")
            return "none"

def listen_for_wake_word():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print(f"Listening for wake word '{ASSISTANT_NAME}'...")
        recognizer.pause_threshold = 1
        recognizer.adjust_for_ambient_noise(source)
        try:
            audio = recognizer.listen(source)
            query = recognizer.recognize_google(audio, language='en-in')
            return query.lower()
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            print("API unavailable. Check your internet connection.")
            return ""

def get_news():
    if not newsapi or NEWS_API_KEY == "YOUR_NEWS_API_KEY":
        speak("News service is not configured. Please check your API key.")
        return
    try:
        top_headlines = newsapi.get_top_headlines(country='in', language='en', page_size=5)
        articles = top_headlines['articles']
        if not articles:
            speak("I couldn't find any top headlines at the moment.")
            return
        speak("Here are the top 5 news headlines:")
        for i, article in enumerate(articles):
            title = article['title']
            speak(f"Headline {i+1}: {title}")
        speak("That's all for now.")
    except Exception as e:
        speak("Sorry, I am unable to fetch the news at this moment.")
        print(f"News API Error: {e}")

def open_application(app_name):
    app_name = app_name.lower().strip()
    if app_name in apps:
        path = apps[app_name]
        speak(f"Opening {app_name}")
        try:
            if 'C:' in path or 'D:' in path:
                os.startfile(path)
            else:
                subprocess.call(['open', path])
        except FileNotFoundError:
            speak(f"Sorry, I could not find the application at the path: {path}")
        except Exception as e:
            speak(f"An error occurred while trying to open {app_name}.")
            print(f"Error: {e}")
    else:
        speak(f"Sorry, the application '{app_name}' is not configured.")

def get_openrouter_response(prompt):
    if not OPENROUTER_API_KEY:
        return "OpenRouter API key is not configured."
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {OPENROUTER_API_KEY}"
    }
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant named Jarvis. Provide concise answers."},
            {"role": "user", "content": prompt}
        ]
    }
    try:
        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content']
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to OpenRouter API: {e}")
        return "I'm having trouble connecting to my knowledge base right now."
    except Exception as e:
        print(f"An error occurred with OpenRouter response: {e}")
        return "I encountered an error while processing your request."

# --- MAIN EXECUTION LOOP ---
if __name__ == "__main__":
    pygame.mixer.init()
    while True:
        text_input = listen_for_wake_word()
        if ASSISTANT_NAME in text_input:
            speak("Yes sir, how can I help you?")
            command = take_command()
            if command == "none":
                continue
            if 'play' in command:
                song = command.replace('play', '').strip()
                speak(f'Playing {song} on YouTube.')
                pywhatkit.playonyt(song)
            elif 'google' in command:
                query = command.replace('google', '').strip()
                speak(f'Searching Google for {query}')
                webbrowser.open(f"https://www.google.com/search?q={query}")
            elif 'youtube' in command:
                query = command.replace('youtube', '').strip()
                speak(f'Searching YouTube for {query}')
                webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
            elif 'news' in command or 'headlines' in command:
                get_news()
            elif 'open' in command:
                app_name = command.replace('open', '').strip()
                open_application(app_name)
            elif 'who is' in command or 'what is' in command or 'tell me about' in command:
                speak("Let me check my sources.")
                response = get_openrouter_response(command)
                speak(response)
            elif 'goodbye' in command or 'exit' in command or 'shut down' in command:
                speak("Goodbye, sir. Shutting down.")
                break
            else:
                speak("That's an interesting question. Let me think.")
                response = get_openrouter_response(command)
                speak(response)
    pygame.mixer.quit()
