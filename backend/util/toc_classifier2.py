from .text_reading import ocr_read_page
import re
from .mapping import get_page_candidate
from .text_reading import lines_bounding_box
from PIL import Image
from pytesseract import image_to_data, Output
import cv2 as cv

def is_toc_by_heuristics(img_src, cropped_img_src):
    image = cv.imread(img_src, cv.IMREAD_GRAYSCALE)
    thresh = cv.adaptiveThreshold(
        image,
        255,
        cv.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv.THRESH_BINARY,
        51,
        13,
    )
    
    data = image_to_data(
        thresh,
        output_type=Output.DICT,
        config="--psm 11 -c preserve_interword_spaces=1",
    )
    
    page_lines = ocr_read_page(img_data=data, y_tolerance=12)
    if(len(page_lines) == 0):return 0 
    key_word_prob = key_word_match(" ".join(page_lines))
    #title to page mapping
    page_candidates = list(map(get_page_candidate, page_lines))
    page_candidates = list(filter(lambda item: item != None, page_candidates))
    is_mapping_ratio = 0
    min_removal_ratio = 0
    if(len(page_candidates) != 0):
        #ratio of lines with page # / lines without page #
        is_mapping_ratio = len(page_candidates)/len(page_lines)
        
        # are the page numbers in increasing order(how many numbers need to be removed for there to be longest non decreaseing sequence)
        min_removal_ratio = 1 - min_removal_for_longest_nondecreasing_seq(page_candidates) / len(page_candidates)
    #line height to page ratio
        #if line height is less than 30% of page, it's less likely to be toc, and likely to be empty page 
    line_height_page_ratio = total_line_height_to_page_ratio(data, img=image)
    #page number positioning
        #do page number consistently appear in the same x regions
    result = (key_word_prob * 0.5) + (is_mapping_ratio * 0.3) + (min_removal_ratio * 0.2)
    if(line_height_page_ratio < 0.3):
        result -= 0.2
    return result
#ratio of height of a bounding box of all the lines/ total page size
#if it is less than 1/3, it is unlikely to be a toc

def total_line_height_to_page_ratio(img_data, img):
    data = img_data
    bounds = lines_bounding_box(data)
    page_height = img.shape[0]
    if(page_height == 0):
        return 0
    total_line_height = bounds["height"] - bounds["top"] 
    return(total_line_height/page_height)
def min_removal_for_longest_nondecreasing_seq(nums):
    arr = [1] * len(nums)

    for i in range(len(nums)):
        for j in range(i):
            if(nums[j] <= nums[i]):
                arr[i] = max(arr[i], arr[j] + 1)
    return len(nums) - max(arr)
def key_word_match(text):
    TOC_TITLE_KEYWORDS = {
        "contents",
        "table of contents",
        "contents of this volume",
        "contents of this book",
        "detailed contents",
        "brief contents",
        "general contents",
        "analytical contents",
        "synopsis",
        "outline of contents",
    }

    TOC_ENTRY_KEYWORDS = {
        "chapter",
        "chap",
        "part",
        "book",
        "section",
        "sec",
        "unit",
        "lesson",
        "lecture",
        "volume",
    }

    text = text.lower()

    # Match complete phrases, including multi-word phrases
    title_found = any(
        re.search(r"\b" + re.escape(keyword) + r"\b", text)
        for keyword in TOC_TITLE_KEYWORDS
    )

    # Extract individual words without punctuation
    words = re.findall(r"\b[a-z]+\b", text)

    key_word_found = sum(
        word in TOC_ENTRY_KEYWORDS
        for word in words
    )

    result = 0

    if title_found:
        result += 0.8

    if key_word_found >= 3:
        result += 0.2

    return result