from os import path, getenv
import dotenv
import pytesseract
backend_root = path.normpath(path.join(__file__, "../"))
env_file = path.join(backend_root, ".env")

def install_env():
    dotenv.load_dotenv(env_file)
    pytesseract.pytesseract.tesseract_cmd = getenv('TESSERACT_PATH')
