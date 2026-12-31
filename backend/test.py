from util.image_util import pdf_to_img_process, image_cropping_process
from training.data_scraping.download import start_download
from os import path, mkdir, cpu_count, rename
import shutil
import glob
from pathlib import Path
from training.tracker import clear_csv
import multiprocessing
from tqdm import tqdm
import math
from PIL import Image
from pytesseract import image_to_data, Output
from loadenv import install_env
from util.toc_classifier2 import is_toc_by_heuristics
from util.text_reading import lines_bounding_box
import cv2 as cv
root_folder = path.normpath(path.join(path.abspath(__file__), "../"))
training_assets_folder = path.normpath(path.join(root_folder, "training_assets"))
img_output_folder = path.normpath(path.join(training_assets_folder, "imgs/"))
pdf_output_folder = path.normpath(path.join(training_assets_folder, "pdfs/"))
cropped_img_folder = path.normpath(path.join(training_assets_folder, "cropped_imgs/"))
toc_label_folder = path.normpath(path.join(training_assets_folder, "toc_label"))
toc_non_label_folder = path.normpath(path.join(training_assets_folder, "toc_non_label"))

def move_img(input_folder, output_folder1, output_folder2):
    srcs = glob.glob(f'{input_folder}/*')
    for src in srcs:
        img = cv.imread(src)
        img_name = path.basename(src)
        cv.imshow("img",img)
        while(True):
            key = cv.waitKey(0) & 0xFF
            if key == ord("1"):
                new_path = path.join(output_folder1, img_name)
                rename(src, new_path)
                print(new_path)
                break
            elif key == ord("2"):
                new_path = path.join(output_folder2, img_name)
                rename(src, new_path)
                print(new_path)
                break
            elif key == ord("x"):
                break
    cv.destroyAllWindows()

#covnert all pdfs in pdf folder to img
def pdfs_pipeline():
    srcs = glob.glob(f'{pdf_output_folder}/*/*')
    pbar = tqdm(total = len(srcs), desc="# of pdfs to img")
    queue = multiprocessing.Queue()
    processes = []
    pdf_groups = []
    c_count = cpu_count()
    group_len = int(math.ceil(len(srcs)/c_count))
    if(group_len == 0 ): group_len = 1
    i = 0
    for i in range(0, len(srcs), group_len):
        pdf_groups.append(srcs[i: i+group_len])
    for pdf_group in pdf_groups:
            p = pdf_to_img_process(queue=queue, input_path_arr=pdf_group, output_folder=img_output_folder, last_page=25, dpi=300)
            p.start()
            processes.append(p)
    for _ in range(len(srcs)):
        result = queue.get()
        # if(result[0]=="success"):
        pbar.update(1)
        # else:
        #     raise Exception(f'failed {result[1]}')
    for process in processes:
        process.join()
    pbar.close()
    queue.close()
    queue.join_thread()

def imgs_pipeline():
    srcs = glob.glob(f'{img_output_folder}/*')
    pbar = tqdm(total = len(srcs), desc="# of imgs to crop")
    queue = multiprocessing.Queue()
    processes = []
    img_groups = []
    group_len = int(math.ceil(len(srcs)/cpu_count()))
    if(group_len == 0 ): group_len = 1
    i = 0
    for i in range(0, len(srcs), group_len):
        img_groups.append(srcs[i: i+group_len])
    for img_group in img_groups:
        p = image_cropping_process(queue=queue, input_path_arr=img_group, crop_folder=cropped_img_folder)
        p.start()
        processes.append(p)
    for _ in range(len(srcs)):
        result = queue.get()
        pbar.update(1)

    for process in processes:
        process.join()
    pbar.close()
    queue.close()
    queue.join_thread()
def replaceColons(input_folder):
    srcs = glob.glob(f'{input_folder}/*')
    for src in srcs:
        new_path = src.replace(":", "_")
        rename(src, new_path)
    

def _is_toc_page(cropped_img_path):
    src_name = path.basename(cropped_img_path)
    img_path = path.join(img_output_folder, src_name)
    prob = is_toc_by_heuristics(img_src=img_path, cropped_img_src=cropped_img_path)
    return img_path, prob

def is_toc_heuristic_pipeline():
    srcs = glob.glob(f'{cropped_img_folder}/*')
    with tqdm(total=len(srcs), desc="# of imgs to classify") as pbar:
        if srcs:
            with multiprocessing.Pool(processes=min(cpu_count() or 1, len(srcs))) as pool:
                for img_path, prob in pool.imap_unordered(_is_toc_page, srcs):
                    pbar.update(1)
                    if prob > 0.4:
                        src_name = path.basename(img_path)
                        new_path = path.normpath(path.join(toc_label_folder, src_name))
                        rename(img_path, new_path)
                        print(img_path)
                        print(prob)
    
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
    if(not Path(toc_label_folder).exists()):
        mkdir(toc_label_folder)
    if(not Path(toc_non_label_folder).exists()):
        mkdir(toc_non_label_folder)
def clear_training_assets():
    clear_csv()
    if(Path(img_output_folder).exists()):
        shutil.rmtree(img_output_folder)
    if(Path(pdf_output_folder).exists()):
        shutil.rmtree(pdf_output_folder)
    if(Path(cropped_img_folder).exists()):
        shutil.rmtree(cropped_img_folder)
    if(Path(toc_label_folder).exists()):
        shutil.rmtree(toc_label_folder)
    if(Path(toc_non_label_folder).exists()):
        shutil.rmtree(toc_non_label_folder)
def main():
    install_env()
    # print("max_downloads: ")
    # max_downloads = int(input())
    # print("is it fresh start(True or False):" )
    # is_fresh_start = True if input() == "True" else False
    # if(is_fresh_start):
    #     clear_training_assets()
    #     initializing_training_assets()
    # print(max_downloads)
    # download_test("internetarchive", max_downloads, pdf_output_folder)
    # pdfs_pipeline()
    # imgs_pipeline()
    # is_toc_heuristic_pipeline()
    # move_img(toc_label_folder, toc_non_label_folder, img_output_folder)
    replaceColons(img_output_folder)

    

if __name__ == "__main__":
    main()