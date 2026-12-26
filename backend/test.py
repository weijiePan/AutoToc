from util.image_util import pdf_to_img, crop_img
from training.data_scraping.download import start_download
from os import path, mkdir
import shutil
import glob
from pathlib import Path
from training.tracker import clear_csv
from tqdm import tqdm

root_folder = path.normpath(path.join(path.abspath(__file__), "../"))
training_assets_folder = path.normpath(path.join(root_folder, "training_assets"))
img_output_folder = path.normpath(path.join(training_assets_folder, "imgs/"))
pdf_output_folder = path.normpath(path.join(training_assets_folder, "pdfs/"))
cropped_img_folder = path.normpath(path.join(training_assets_folder, "cropped_imgs/"))
#covnert all pdfs in pdf folder to img
def pdfs_pipeline():
    srcs = glob.glob(f'{pdf_output_folder}/*')
    pbar = tqdm(total = len(srcs), desc="# of pdfs to img")
    for src in srcs:
            for pdf in glob.glob(f'{src}/*'):
                pdf_to_img(input_path=pdf, output_folder=img_output_folder, last_page=25, dpi=300)
                pbar.update(1)
def imgs_pipeline():
    srcs = glob.glob(f'{img_output_folder}/*')
    pbar = tqdm(total=len(srcs), desc="# of images to crop")
    for src in srcs:
        crop_img(img_source=src, crop_folder=cropped_img_folder)
        pbar.update(1)
    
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
    clear_csv()
    if(Path(img_output_folder).exists()):
        shutil.rmtree(img_output_folder)
    if(Path(pdf_output_folder).exists()):
        shutil.rmtree(pdf_output_folder)
    if(Path(cropped_img_folder).exists()):
        shutil.rmtree(cropped_img_folder)
    
def main():
    print("max_downloads: ")
    max_downloads = int(input())
    print("is it fresh start(True or False):" )
    is_fresh_start = True if input() == "True" else False
    if(is_fresh_start):
        clear_training_assets()
    initializing_training_assets()
    download_test("internetarchive", max_downloads, pdf_output_folder)
    pdfs_pipeline()
    imgs_pipeline()
if __name__ == "__main__":
    main()