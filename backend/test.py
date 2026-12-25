from util.image_util import pdf_to_img, crop_img
from os import path
import glob
root_folder = path.abspath(__file__)
test_pdf = path.normpath(path.join(root_folder, "../", "training_assets", "abolitionofsecre00belm", "abolitionofsecre00belm.pdf"))
img_output_folder = path.normpath(path.join(root_folder, "../", "training_assets", "imgs/"))
def crop_test():
    for file in glob.glob(img_output_folder):
        crop_img(file)

def main():
    crop_test()

main()