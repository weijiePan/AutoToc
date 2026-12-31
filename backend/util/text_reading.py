from pathlib import Path
from PIL import Image
import pytesseract
from pytesseract import Output
from pypdf import PdfReader
import re
from .mapping import get_page_candidate
from os import path, getenv
from dotenv import load_dotenv
#check the word count in a random selection of page
#if no word found, then it is scanned
backend_root = Path(__file__).resolve().parents[1]
env = backend_root / ".env"
load_dotenv(dotenv_path=env)
def is_scanned(pdf_source:str, reader=None):
    arr = [0.2, 0.4, 0.45, 0.65, 0.7, 0.8]
    pdf_reader = PdfReader(pdf_source) if reader == None else reader 
    not_scanned = 0
    for i in arr:
        target_pg = int(i * len(pdf_reader.pages))
        txt = pdf_reader.pages[target_pg].extract_text()
        if(len(txt) > 0):
            not_scanned += 1
    return False if ((not_scanned / len(arr)) > 0.3) else True
def clean_up_title(title: str) -> str:
    DOTS_RE = re.compile(r'\.{3,}')
    LEAD_RE = re.compile(r'^(?:(?:[A-Za-z0-9]+\.)+[A-Za-z0-9]+|\d+)[\s.\-:)]*')
    TRAIL_RE = re.compile(r'(?:[\s\-:]+|\s+)\d+$')
    text = title.strip()
    if not text:
        return ""
    # 1. Remove runs of 3+ dots anywhere (e.g., table-of-contents leaders)
    text = DOTS_RE.sub('', text).strip()

    # 2. Remove leading hierarchical codes (A.1.1, 2.2.2) or leading numbers (6 preface)
    after_lead = LEAD_RE.sub('', text, count=1).strip()
    text = after_lead or text

    # 3. Remove trailing numbers along with their preceding spaces/separators (preface 6 -> preface)
    after_trail = TRAIL_RE.sub('', text).strip()
    text = after_trail or text
    return text

#split a page's text into lines separated by \n
def page_to_lines(str:str):
    if(str == None): return None
    return list(filter(lambda line: line,list(str.splitlines())))
#reads pages in terms of 0 index
def read_lines(pdf_source:str, page:int, page_readings: list[str], reader=None):
    pdf_reader = PdfReader(pdf_source) if reader == None else reader 
    if(page <= 0 or page > len(pdf_reader.pages)): raise Exception("page size out of bound")
    lines = None
    if(page_readings[page] != ""): return page_to_lines(page_readings[page])
    if(is_scanned(pdf_source)):
        lines = page_to_lines(ocr_read_page(pdf_source=pdf_source, page=page))
    else:    
        lines = page_to_lines(pypdf_read_page(pdf_source=pdf_source, page=page))
        if(len(lines) == 0):
            lines = page_to_lines(ocr_read_page(pdf_source=pdf_source, page=page))
        for l in lines:
            if(get_page_candidate(l) != None):
                return lines
        lines = page_to_lines(ocr_read_page(pdf_source=pdf_source, page=page))
    return lines
    
def read_page(pdf_source:str, page:int, page_readings: list[str], reader=None ):
    pdf_reader = PdfReader(pdf_source) if reader == None else reader 
    page_txt = None
    if(page_readings[page] != ""): return page_readings[page]
    if(is_scanned(pdf_source)):
        page_txt = ocr_read_page(pdf_source=pdf_source, page=page)
    else:    
        page_txt = pypdf_read_page(pdf_source=pdf_source, page=page)
        if(len(page_txt) == 0):
            page_txt = ocr_read_page(pdf_source=pdf_source, page=page)
    if(page != None):
        page_readings[page] = page_txt
    return page_txt

#get a bounding box for all the lines in a page
# returns left, top, width, height    
def lines_bounding_box(img_data):
    top_sorted = sorted(img_data["top"])
    left_sorted = sorted(img_data["left"])
    top = float(top_sorted[0])
    left = float(left_sorted[0])
    height = float(top_sorted[-1] - top)
    width = float(left_sorted[-1] - left)
    return({
        "top":top,
        "left":left,
        "height":height,
        "width":width
    })
#group together words based on vertical position 
#return all the lines in a page
def ocr_read_page(
    img_data,
    y_tolerance: int = 12,
) -> list[str]:
   
    result =[]
    data = img_data
    word_heights = sorted(data["height"])
    word_height_median = word_heights[int(len(word_heights)/2)] if len(word_heights) % 2 == 1 else ((word_heights[int(len(word_heights)/2)-1]) +(word_heights[int(len(word_heights)/2)])) 
    y_center = None
    result_row = -1
    for text, conf, top, height in zip(data["text"], data["conf"], data["top"], data["height"]):
        if text.strip():   #low confidence text removed
            if(float(conf)>0.6):
                #each new result row is decided upon a starting y center
                #if new text exceeds a distance of y_tolerance, a new row is established
                current_y_center = top + height/2
                if(y_center == None or abs(current_y_center - y_center) > y_tolerance):
                    y_center = current_y_center
                    result_row+=1
                    result.append([text])
                else:
                    result[result_row].append(text)
    result = list(map(lambda line_arr: " ".join(line_arr), result))
    return(result)

#extract the lines from a page by reading the pdf
#adjusts page since pypdf reads at index 0
def pypdf_read_page(pdf_source:str, page:int, reader=None):

    if(page < 0): return(None)
    page -= 1
    pdf_reader = PdfReader(pdf_source) if reader == None else reader 
    page = pdf_reader.pages[page]
    lines=""
    # lines = page.extract_text(extraction_mode="layout")
    if(lines == ""):
        lines =  page.extract_text()
    #extraction_mode=layout can cause some pages to not show up
    return lines
