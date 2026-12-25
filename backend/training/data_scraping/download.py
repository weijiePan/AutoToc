from .downloader.archive_downloader import download_from_identifier, find_books_meta,find_collection_size
import csv
from pathlib import Path
from os import path
from tqdm import tqdm


def start_download(source, max, download_folder):
    match(source):
        case "internetarchive":
            archive_download(max, download_folder)
    return None
def archive_download(max, download_folder):
    collections = { "newyorkpubliclibrary":0}
    metas = {}
    max_count = max
    for collection in collections:
        collections[collection] = find_collection_size(collection=collection)
        search_limit = min(max_count, collections[collection])
        find_books_meta(collection, search_limit, metas)
    pbar = tqdm(total = len(metas), desc = "Items to download")
    for identifier, meta in metas.items():
        download_from_identifier(identifier, download_folder)
        pbar.update(1)

