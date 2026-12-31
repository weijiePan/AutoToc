from backend.util import text_reading as tread
from backend.util import toc_classifier as toc
from pypdf import PdfReader
from backend.util.image_util import pdf_to_img_specific_pg
import backend.util.mapping as mapping
from pathlib import Path
import re
is_scanned = False
toc_discovery_limit = 12
compensator_discovery_limit = 20

            

#return a list of tuples: (chapter title, page number)
#automatically determines toc, but can be overriden with start and end
def extract_toc(pdf_source:str, start = None, end = None):
    start_pg = start
    end_pg = end
    pdf_reader = PdfReader(pdf_source)
    page_readings = [""] * len(pdf_reader.pages) 
    mappings:list[(str, int)] = []
    #if start and end given, just scan start and end for mapping
    if(start_pg != None and end_pg != None):
        #adjusts start index of 1 back to index of 0
        pages:list[list[str]] = []
        for i in range(start_pg, end_pg + 1):
            txt = tread.read_lines(pdf_source, i , page_readings, reader=pdf_reader)
            if(txt):
                pages.append(txt)
        for page in pages:
            for line in page:
                if line:
                    p = mapping.get_page_candidate(line)
                    if(p != None): 
                            mappings.append((tread.clean_up_title(line), int(p)))
    else:
        #if start or end not given, find toc regions automatically
        #check mapping found for each region
        #return the mapping with the most matches
        result = toc.get_toc_region(pdf_source, page_readings, 10)
        if(result == None):
            result = [(1,20)]
        for start,end in result:
            map_candidates = []
            pages:list[list[str]] = []
            for i in range(start, end + 1):
                txt = tread.read_lines(pdf_source, i , page_readings, reader=pdf_reader)
                if(txt):
                    pages.append(txt)
            for page in pages:
                for line in page:
                    if line:
                        p = mapping.get_page_candidate(line)
                        if(p != None): 
                                map_candidates.append((tread.clean_up_title(line), int(p)))
            if(len(map_candidates) >  len(mappings)):
                mappings = map_candidates

    

    # print(mapping.main_page_compensate_constant(pdf_source, mappings, end_pg, page_readings, 30, pdf_reader))
    return mappings




