import multiprocessing
from streamlit_desktop_app import start_desktop_app

if __name__ == "__main__":
    multiprocessing.freeze_support()   # Важно за Windows
    
    start_desktop_app(
        script_path="chatbot_streamlit.py",
        title="Venus AI",
        width=1150,
        height=850
    )