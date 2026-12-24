from downloader.archive_downloader import download_from_identifier, find_books_meta,find_collection_size
import csv
from pathlib import Path
from os import path
from tqdm import tqdm
current_folder = Path(".").resolve()
downloads_csv = path.join(current_folder, "downloaded.csv")
def start_download(source):
    logger = downloads_csv
    match(source):
        case "internetarchive":
            archive_download()
    return None

def archive_download():
    collections = {"americana":0, "newyorkpubliclibrary":0}
    
    metas = {}
    max_count = 30

    expected_downloads = 0
    downloaded = 0
    skipped = 0
    
    for collection in collections:
        search_limit = min(max_count, collections[collection])
        expected_downloads+=search_limit
        collections[collection] = find_collection_size(collection=collection)
        find_books_meta(collection, search_limit, metas)

    with open(downloads_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "creator", "imagecount", "ocr"])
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
    for i in tqdm(range(1000)):
        print('hi')

start_download(source="internetarchive")