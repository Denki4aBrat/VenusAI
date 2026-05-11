import os
import sys
from streamlit.web import cli as stcli

if __name__ == "__main__":
    # Задаваме пътя към твоя главен файл
    sys.argv = ["streamlit", "run", "chatbot_streamlit.py",
                "--server.port=8501",
                "--server.headless=true",
                "--global.developmentMode=false"]
    
    os.chdir(os.path.dirname(__file__))
    stcli.main()