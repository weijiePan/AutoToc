
import cv2 as cv
from pathlib import Path
import os
import numpy as np
import pandas as pd
import pickle
import re
from pypdf import PdfReader
from .image_util import pdf_to_img_specific_pg
import backend.util.mapping as mapping
import backend.util.text_reading as tread


py_root = Path.joinpath(Path(__file__).resolve(), "../../../").resolve()
dtc_source = Path.joinpath(py_root, "model/toc_predictor_x").resolve()

def get_toc_region(pdf_source:str, page_readings, toc_discovery_limit, reader = None):
    toc_candidates = []

    #finds the toc region via either machine learning model(more precise but likely to fail for more varied sample),
    #find toc region via regex(works more generally)
    toc_candidates = get_toc_candidates_via_model(pdf_source, toc_discovery_limit, reader)
    if(len(toc_candidates) == 0):
        toc_candidates = get_toc_candidates_via_regex(pdf_source, page_readings, toc_discovery_limit, reader)
    if(len(toc_candidates) == 0): return(None) 
    left = 0
    right = 0
    regions = []#store (start,end ) for diff region
    while(left < len(toc_candidates) and right < len(toc_candidates)):
        if(right < len(toc_candidates) - 1 and toc_candidates[right + 1] - toc_candidates[right] <= 1  ):
            right+=1
        else:
            regions.append((toc_candidates[left], toc_candidates[right]))
            right += 1
            left = right
    # each page is included not just the interval between each page, the +1 adjusts for that
    return regions


def get_toc_candidates_via_regex(pdf_source:str, page_readings, toc_discovery_limit, reader = None):
    #scanned->check if reading exists->get new reading or operate on existing reading
    #not scanned->check if reading exists, else read via python
    toc_candidates = []
    pdf_reader = PdfReader(pdf_source) if reader == None else reader 
    for i in range(1, min(len(pdf_reader.pages), toc_discovery_limit) + 1):
        print(f'analyzing page:{i + 1} for toc_region via regex')
        img = pdf_to_img_specific_pg(pdf_source, i)
        if(not img): continue
        if(is_toc_by_regex(tread.read_lines(pdf_source, i, page_readings))):
            print(f'${i} is toc')
            toc_candidates.append(i)
    #find the largest continous region containing toc
    if(len(toc_candidates) == 0): return([]) 
    return toc_candidates
    


    pass
def get_toc_candidates_via_model(pdf_source:str, toc_discovery_limit, reader = None):
    toc_candidates = []
    reader = PdfReader(pdf_source)
    for i in range(0, min(len(reader.pages), toc_discovery_limit) + 1):
        print(f'analyzing page:{i + 1} for toc_region via model')
        img = pdf_to_img_specific_pg(pdf_source, i)
        if(not img): continue
        prob = is_toc_by_model(img)
        print(f'page ${i} has probability of: {prob}')
        if(prob > 0.7):
            print(f'${i} is toc')
            toc_candidates.append(i)
    #find the largest continous region containing toc

    if(len(toc_candidates) == 0): return([]) 
    return toc_candidates
    

#check if a percent of a page's lines are toc candidates, if it's below, then the page is not a toc
def is_toc_by_regex(lines:list[str], tolerance = 0.7):
    if(len(lines) == 0): return False
    total_size = len(lines)
    
    possible_toc_size = 0
    for line in lines:
        if(line and mapping.get_page_candidate(line) != None ):
            possible_toc_size += 1
    print(possible_toc_size/total_size)
    return True if (possible_toc_size/total_size) > tolerance else False
#given the path to an image, determine if it is a table of contents page
def is_toc_by_model(source_path:str):
    if(not source_path): return []
    final_arr = []
    dtc = pickle.load(open(dtc_source, "rb"))
    img_name = Path(source_path).as_posix()
    img = cv.imread(img_name,0)
    ret, thresh = cv.threshold(img, 240, 255, cv.THRESH_BINARY_INV)
    coords = cv.findNonZero(thresh)

    min_percentage = 0.4
    prob_compensation = 0
    if coords is not None:
        x, y, w, h = cv.boundingRect(coords)
        pad = 5
        h_img, w_img = img.shape
        y1 = max(0, y - pad)
        y2 = min(h_img, y + h + pad)
        x1 = max(0, x - pad)
        x2 = min(w_img, x + w + pad)
        cropped = img[y1:y2, x1:x2]
        crop_to_full = y2/h_img
        # if(crop_to_full < min_percentage):
        #     #lower prob for less than half full page
        #     prob_compensation -= 0.2
    else:
        cropped = img
        #lower prob if empty page
        prob_compensation -= 0.4

    resized = cv.resize(cropped, (256, 256), interpolation=cv.INTER_LINEAR)
    arr = pd.DataFrame(resized)   
    arr = arr.mean(axis=0).to_frame().T
    probs = dtc.predict_proba(arr)
    return probs[0][1] + prob_compensation