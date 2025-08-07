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
NEWS_API_KEY = "a2704a0767cd4c52a3999918ecd61f59"  # <-- PASTE YOUR NEWS API KEY HERE
DEEPSEEK_API_KEY = "sk-a78d739cc9ff45f28b6425577e8eeea6" # <-- PASTE YOUR DEEPSEEK API KEY HERE
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"

# Configure app paths based on your Operating System
# Using raw strings (r"...") is recommended for Windows paths to avoid issues with backslashes.
apps = {
    'vscode': r'C:\Users\YOUR_USERNAME\AppData\Local\Programs\Microsoft VS Code\Code.exe', # Replace YOUR_USERNAME
    'notepad': r'C:\Windows\System32\notepad.exe',
    'telegram': r'C:\Users\yashh\AppData\Roaming\Telegram Desktop\Telegram.exe',
    'chrome':   r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    'edge':     r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    # --- Add more apps for Windows here ---
    'calculator': '/System/Applications/Calculator.app',
    'safari': '/System/Applications/Safari.app',
    # --- Add more apps for macOS here ---
}


# --- INITIALIZATION ---
try:
    # Initialize News Client
    newsapi = NewsApiClient(api_key=NEWS_API_KEY)
except Exception as e:
    print(f"News API Initialization failed. Please check your API key. Error: {e}")
    # We can continue without news functionality
    newsapi = None

# --- HELPER FUNCTIONS ---

def speak(text):
    """Converts text to speech using Google's TTS engine and plays it with Pygame."""
    if not text:
        return
    print(f"Jarvis: {text}")
    try:
        # Create a gTTS object
        tts = gTTS(text=text, lang='en-in', slow=False)
        
        # Save the audio to a temporary file
        temp_audio_file = "jarvis_response.mp3"
        tts.save(temp_audio_file)
        
        # Load and play the audio file with Pygame
        pygame.mixer.music.load(temp_audio_file)
        pygame.mixer.music.play()
        
        # Loop to wait for the audio to finish playing
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(5)
            
        # Stop the music player and unload the file
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()

        # Add a small delay to ensure the file is released by pygame
        time.sleep(0.2)
        
        # Remove the temporary audio file
        os.remove(temp_audio_file)

    except Exception as e:
        print(f"Error in text-to-speech: {e}")
        print("Could not speak due to an error. Check your internet connection.")

def greet():
    """Greets the user based on the time of day."""
    hour = datetime.datetime.now().hour
    if 0 <= hour < 12:
        speak("Good morning, sir.")
    elif 12 <= hour < 18:
        speak("Good afternoon, sir.")
    else:
        speak("Good evening, sir.")
    speak("I am Jarvis. How may I assist you today?")

def take_command():
    """Listens for voice commands from the user and returns them as text."""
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
    """Listens continuously for the wake word."""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print(f"Listening for wake word '{ASSISTANT_NAME}'...")
        recognizer.pause_threshold = 1
        recognizer.adjust_for_ambient_noise(source)
        try:
            # Listen indefinitely for the wake word
            audio = recognizer.listen(source)
            query = recognizer.recognize_google(audio, language='en-in')
            return query.lower()
        except sr.UnknownValueError:
            return "" # Ignore if speech is not understood
        except sr.RequestError:
            print("API unavailable. Check your internet connection.")
            return ""

def get_news():
    """Fetches and reads top news headlines."""
    if not newsapi or NEWS_API_KEY == "YOUR_NEWS_API_KEY":
        speak("News service is not configured. Please check your API key.")
        return
    try:
        # Fetch top headlines from India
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
    """Opens a desktop application."""
    app_name = app_name.lower().strip()
    if app_name in apps:
        path = apps[app_name]
        speak(f"Opening {app_name}")
        try:
            if 'C:' in path or 'D:' in path: # Simple check for Windows
                os.startfile(path)
            else: # Assume macOS or Linux
                subprocess.call(['open', path])
        except FileNotFoundError:
            speak(f"Sorry, I could not find the application at the path: {path}")
        except Exception as e:
            speak(f"An error occurred while trying to open {app_name}.")
            print(f"Error: {e}")
    else:
        speak(f"Sorry, the application '{app_name}' is not configured.")

def get_deepseek_response(prompt):
    """Gets a response from the DeepSeek LLM."""
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY == "YOUR_DEEPSEEK_API_KEY":
        return "DeepSeek API key is not configured. Please add it to the script."

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
    }
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant named Jarvis. Provide concise answers."},
            {"role": "user", "content": prompt}
        ]
    }
    try:
        response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content']
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to DeepSeek API: {e}")
        return "I'm having trouble connecting to my knowledge base right now."
    except Exception as e:
        print(f"An error occurred with DeepSeek response: {e}")
        return "I encountered an error while processing your request."

# --- MAIN EXECUTION LOOP ---
if __name__ == "__main__":
    pygame.mixer.init()
    # greet() # Uncomment this line if you want Jarvis to greet you on startup
    while True:
        text_input = listen_for_wake_word()

        if ASSISTANT_NAME in text_input:
            speak("Yes sir, how can I help you?")
            command = take_command()

            if command == "none":
                continue

            # --- Command Processing Logic ---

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
                response = get_deepseek_response(command)
                speak(response)
            
            elif 'goodbye' in command or 'exit' in command or 'shut down' in command:
                speak("Goodbye, sir. Shutting down.")
                break

            else:
                speak("That's an interesting question. Let me think.")
                response = get_deepseek_response(command)
                speak(response)
    
    pygame.mixer.quit()
