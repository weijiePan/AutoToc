from pdf2image import convert_from_path, convert_from_bytes
from pathlib import Path
import os
import tempfile
import cv2 as cv
import multiprocessing
class image_cropping_process(multiprocessing.Process):
    def __init__(self,queue, input_path_arr, crop_folder:str):
        super().__init__()
        self.queue = queue
        self.inputs = input_path_arr
        self.crop_folder = crop_folder
    def run(self):
        for input in self.inputs:
            crop_img(img_source=input, crop_folder=self.crop_folder)
            self.queue.put(("success", input))
class pdf_to_img_process(multiprocessing.Process):
    def __init__(self,queue, input_path_arr, output_folder:str, last_page, dpi):
        super().__init__()
        self.queue = queue
        self.inputs = input_path_arr
        self.output_folder = output_folder
        self.last_page = last_page
        self.dpi = dpi
    def run(self):
        for input in self.inputs:
            pdf_to_img(input_path=input, output_folder=self.output_folder, last_page=self.last_page, dpi = self.dpi)
            self.queue.put(("success", input))
       
def pdf_to_img(input_path:str, output_folder:str, last_page, dpi=200):
    images = convert_from_path(pdf_path=input_path, last_page=last_page, dpi=dpi)
    input_name = Path(input_path).stem
    i = 0
    for image in images:
        if(i > last_page): 
            break
        o = Path(output_folder).joinpath(f'{input_name}pg:{i}.png') 
        image.save(o)
        i+=1

#return a temp file representing the image
def pdf_to_img_specific_pg(pdf_source:str, page:int):
    #return a temp file
    images = convert_from_path(pdf_source, first_page = page, last_page=page, use_cropbox=True, dpi=300)
    if(len(images) == 0): return(None)
    input_name = Path(pdf_source).stem
    fd, temp_path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    images[0].save(temp_path)
    return temp_path
def crop_img(img_source:str, crop_folder:str):
    img = cv.imread(img_source)
    img = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
    ret, thresh = cv.threshold(img, 0,255, cv.THRESH_BINARY_INV + cv.THRESH_OTSU )
    points = cv.findNonZero(thresh)    
    x,y,w,h = cv.boundingRect(points)
    thresh = cv.rectangle(thresh, (x,y), (x+w, y+h), (255, 255,255),2)
    height, width = img.shape[:2]
    min_start =  (y - 2 if (y - 2) >= 0 else 0, x - 2 if (x - 2) >= 0 else 0 )
    min_end =  (y+h + 2 if (y + h + 2) <= height else height, x + w + 2 if (x + w + 2) <= width else width )
    cropped = img[ min_start[0]:min_end[0], min_start[1]:min_end[1]]
    img_name = Path(img_source).name
    cv.imwrite(Path(crop_folder).joinpath(img_name).resolve(), cropped)

         
