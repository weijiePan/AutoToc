import sys
import os
from pathlib import Path
from dotenv import load_dotenv, dotenv_values 
from backend.util import text_reading as tread
# from utiltoc_extraction import extract_toc, get_toc_region, main_page_compensate_constant
from backend.util import toc_classifier as toc
from backend.util.text_reading import is_scanned
from toc_extraction import extract_toc

src = Path.joinpath(Path(__file__), "../../../../").resolve()
tmp = Path.joinpath(src, "tmp").resolve()
imp = Path.joinpath(tmp, "import").resolve()
file1 = Path.joinpath(imp, "abc.pdf").resolve()
file2 = Path.joinpath(imp, "cme.pdf").resolve()
file3 = Path.joinpath(imp, "HowToProveIt.pdf").resolve()
file4 = Path.joinpath(imp, "The-Changing-World-Order_Ray-Dalio.pdf").resolve()

env = Path.joinpath(src, "../.env").resolve()
load_dotenv(env)
f = file1
p = 2
toc_end = 5
# mapping = extract_toc(f)
# constant = main_page_compensate_constant(f, mapping, 9 )
# print(mapping)
# print(constant)
page_reading = [""] * 1000
#machine model recognizes empty page as toc candidate, 
#training data
#include empty pages
#include scanned pages
print(extract_toc(f))
