from backend.training.data_scraping.downloader.archive_downloader import download_from_identifier, find_books_meta,find_collection_size
import csv
from pathlib import Path
from os import path
from tqdm import tqdm
current_folder = Path(".").resolve()
root = path.normpath(path.join(current_folder, "../"))
download_folder = path.normpath(path.join(root, "download"))
downloads_csv = path.join(current_folder, "downloaded.csv")

def start_download(source):
    logger = downloads_csv

    match(source):
        case "internetarchive":
            archive_download()
    return None

def archive_download():
    collections = { "newyorkpubliclibrary":0}
    
    metas = {}
    max_count = 100
    
    for collection in collections:
        collections[collection] = find_collection_size(collection=collection)
        search_limit = min(max_count, collections[collection])
        find_books_meta(collection, search_limit, metas)

    with open(downloads_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["identifier", "title", "creator", "imagecount", "ocr", "downloaded"])
        writer.writeheader()
        for identifier, meta in metas.items():
            writer.writerow({
                "identifier":identifier,
                "title":meta["title"],
                "creator":meta["creator"],
                "imagecount":meta["imagecount"],
                "ocr":meta["ocr"],
                "downloaded":False,
            }) 
    pbar = tqdm(total = len(metas))
    for identifier, meta in metas.items():
        download_from_identifier(identifier, download_folder)
        pbar.update(1)

start_download(source="internetarchive")