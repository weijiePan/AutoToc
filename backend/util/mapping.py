import re
from pypdf import PdfReader

def get_page_candidate(line:str):
    if(not line): raise Exception("empty line")
    left = r'^[0-9]+'
    right = r'[0-9]+$'
    right_match = re.search(right, line)
    left_match = re.search(left, line)
    if(left_match == None and right_match == None): return(None)
    if(left_match == None):
        #no chapter accompanying page,(likely line is the page #)
        if(len(right_match.group()) == len(line)): return None
        return int(right_match.group())
    elif(right_match == None):
        if(len(left_match.group()) == len(line)): return None
        return int(left_match.group())
    else:
        if(len(left_match.group()) == len(line)): return None
        if(len(right_match.group()) == len(line)): return None
        if int(left_match.group()) > int(right_match.group()):
            return int(left_match.group())
        else:
            return int(right_match.group())
    
#constant such that expected_page_# + constant = actual_page_#
def main_page_compensate_constant(pdf_source:str, mapping, toc_end, page_readings, compensator_discovery_limit = 30, reader = None):
    from .text_reading import read_page

    if(toc_end == None): raise Exception("toc not given")
    pdf_reader = PdfReader(pdf_source) if reader == None else reader 
    start = toc_end + 1

    if(start > len(pdf_reader.pages)): raise Exception("insufficient page count") 
    end = min(start + compensator_discovery_limit, len(pdf_reader.pages))
    for i in range(start, end):
        print(f'page{i}')
        txt = read_page(pdf_source, i, page_readings, pdf_reader).replace("\n", " ")
        if(re.search(mapping[0][0], txt)!= None):
                return i - mapping[0][1]
    return None
    