from util.image_util import pdf_to_img, crop_img
from training.data_scraping.download import start_download
from os import path, mkdir
import shutil
import glob
from pathlib import Path
root_folder = path.normpath(path.join(path.abspath(__file__), "../"))
training_assets_folder = path.normpath(path.join(root_folder, "training_assets"))
img_output_folder = path.normpath(path.join(training_assets_folder, "imgs/"))
pdf_output_folder = path.normpath(path.join(training_assets_folder, "pdfs/"))
cropped_img_folder = path.normpath(path.join(training_assets_folder, "cropped_imgs/"))
#covnert all pdfs in pdf folder to img
def pdfs_pipeline():
    srcs = glob.glob(f'{pdf_output_folder}/*')
    for src in srcs:
            for pdf in glob.glob(f'{src}/*'):
                pdf_to_img(input_path=pdf, output_folder=img_output_folder, last_page=25, dpi=300)
    
def imgs_pipeline():
    srcs = glob.glob(f'{img_output_folder}/*')
    for src in srcs:
        crop_img(img_source=src, crop_folder=cropped_img_folder)
    
def download_test(source, max, download_folder):
    start_download(source=source, max=max, download_folder=download_folder)
    return glob.glob(f'{download_folder}/*')
def initializing_training_assets():
    if(not Path(img_output_folder).exists()):
        mkdir(img_output_folder)
    if(not Path(pdf_output_folder).exists()):
        mkdir(pdf_output_folder)
    if(not Path(cropped_img_folder).exists()):
        mkdir(cropped_img_folder)
def clear_training_assets():
    shutil.rmtree(img_output_folder)
    shutil.rmtree(pdf_output_folder)
    shutil.rmtree(cropped_img_folder)
    
def main():
    # clear_training_assets()
    # initializing_training_assets()
    # download_test("internetarchive", 1, pdf_output_folder)
    # pdfs_pipeline()
    imgs_pipeline()
    
main()